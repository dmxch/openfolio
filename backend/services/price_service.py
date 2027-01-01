import asyncio
import logging
import math
import time

from yf_patch import is_future, yf_download, yf_fast_info

from config import settings
from constants.currencies import is_pence, may_quote_in_pence
from services import cache
from services.api_utils import fetch_json, fetch_json_coingecko

logger = logging.getLogger(__name__)


def _in_event_loop() -> bool:
    """Check if we're running inside an asyncio event loop (would block on sync HTTP)."""
    try:
        asyncio.get_running_loop()
        return True
    except RuntimeError:
        return False


def _db_fallback_entry(row: dict) -> dict:
    """Cache-Eintrag aus einer price_cache-Zeile.

    change_pct ist None: die Zeile kennt die Tagesänderung nicht. Eine 0 stünde
    im geteilten Cache als echter Wert und die App zeigte ausserhalb der
    Worker-Zeiten für jeden Titel 0,00 %.
    """
    return {"price": row["price"], "currency": row["currency"], "change_pct": None}


def _change_pct(last: float, previous: float | None) -> float | None:
    """Tagesaenderung in Prozent, None ohne Vortageskurs (eine 0 saehe echt aus)."""
    if not previous or not math.isfinite(previous):
        return None
    return round(float((last - previous) / previous * 100), 2)


def get_stock_price(ticker: str, allow_live_fetch: bool = True) -> dict | None:
    cache_key = f"price:{ticker}"
    cached = cache.get(cache_key)
    if cached is not None:
        return cached

    # DB cache (today)
    from services.cache_service import get_cached_price_sync
    db_cached = get_cached_price_sync(ticker, fallback_days=0)
    if db_cached and not db_cached.get("stale"):
        result = _db_fallback_entry(db_cached)
        cache.set(cache_key, result)
        return result

    # Skip blocking yfinance call if running on the event loop —
    # the Worker refreshes prices every 60s, so we fall through to DB fallback.
    if not allow_live_fetch or _in_event_loop():
        db_fallback = get_cached_price_sync(ticker, fallback_days=5)
        if db_fallback:
            result = _db_fallback_entry(db_fallback)
            cache.set(cache_key, result)
            return result
        return None

    try:
        # ueber den Wrapper (Lock + yfinance-eigene Session): ein rohes
        # yf.Ticker() laeuft am Lock vorbei auf den globalen YfData-Singleton.
        # yf_fast_info liest die Felder, solange das Lock gehalten ist:
        # fast_info laedt jedes Feld erst beim Zugriff.
        # Futures: yfinance liest previous_close aus Stundenkursen mit period="5d",
        # das Yahoo fuer sie nicht mehr liefert. Der andere Wert kommt aus Tageskursen.
        previous_field = "regular_market_previous_close" if is_future(ticker) else "previous_close"
        fi = yf_fast_info(ticker, ("last_price", previous_field, "currency"))
        last_price, previous_close, currency = fi["last_price"], fi[previous_field], fi["currency"]
        if not currency and may_quote_in_pence(ticker):
            # Pence oder Pfund ist offen. Der Schlüssel price:<Ticker> gilt für alle
            # Nutzer: lieber der Rückfall unten als ein 100-fach zu hoher Kurs.
            raise ValueError("quote currency unknown")
        # Wie im laufenden Abruf (cache_service): Kurse stehen in Pfund, nie in Pence.
        divisor = 100.0 if is_pence(currency) else 1.0
        result = {
            "price": round(float(last_price) / divisor, 4),
            "currency": "GBP" if is_pence(currency) else (currency or "USD"),
            "change_pct": _change_pct(last_price, previous_close),
        }
        cache.set(cache_key, result)
        return result
    except Exception:
        logger.debug(f"yfinance price fetch failed for {ticker}", exc_info=True)

    # DB fallback (last 5 days)
    db_fallback = get_cached_price_sync(ticker, fallback_days=5)
    if db_fallback:
        result = _db_fallback_entry(db_fallback)
        cache.set(cache_key, result)
        return result

    return None


def get_stock_prices_bulk(tickers: list[str]) -> dict[str, dict]:
    """Resolve prices for many tickers with ONE sync DB session (Review 2026-07-02, M27).

    Semantik identisch zum Event-Loop-Pfad von get_stock_price: erst
    Redis/Memory-Cache (``price:{ticker}``), dann price_cache-DB (bis 5 Tage
    zurueck) — aber gebatcht via get_cached_prices_batch_sync statt 1-2
    Sync-Sessions pro Ticker. DB-Treffer werden in den App-Cache
    zurueckgeschrieben, damit Einzel-Consumer warm bleiben. Ticker ohne
    Treffer fehlen im Ergebnis — Caller fallen pro Ticker auf
    get_stock_price zurueck.

    Sync (blocking Redis + DB I/O) — aus async Context via asyncio.to_thread
    aufrufen.
    """
    result: dict[str, dict] = {}
    misses: list[str] = []
    unique = list(dict.fromkeys(tickers))
    # Ein Roundtrip (MGET) statt eines GET je Ticker.
    cached_prices = cache.get_many([f"price:{t}" for t in unique])
    for ticker in unique:
        cached = cached_prices.get(f"price:{ticker}")
        if cached is not None:
            result[ticker] = cached
        else:
            misses.append(ticker)

    if misses:
        from services.cache_service import get_cached_prices_batch_sync
        db_rows = get_cached_prices_batch_sync(misses, fallback_days=5)
        for ticker, row in db_rows.items():
            entry = _db_fallback_entry(row)
            cache.set(f"price:{ticker}", entry)
            result[ticker] = entry

    return result


def _crypto_price_from_db(coingecko_id: str) -> dict | None:
    """Letzter CoinGecko-Kurs aus price_cache (bis 5 Tage alt), sonst None.

    Der Worker legt Krypto-Kurse unter «CG:<coingecko_id>» ab, nie unter dem
    frei wählbaren Anzeige-Ticker der Position. Ohne diesen Rückgriff fehlte
    ausserhalb der Worker-Zeiten (TTL des App-Cache: 15 Minuten) jeder Kurs.
    Sync (DB I/O).
    """
    from services.cache_service import crypto_price_key, get_cached_price_sync
    row = get_cached_price_sync(crypto_price_key(coingecko_id), fallback_days=5)
    # Ein auf 0 gerundeter Kleinstkurs ist kein Kurs.
    if not row or not row.get("price") or row["price"] <= 0:
        return None
    result = {"price": row["price"], "currency": "CHF", "change_pct": None}
    cache.set(f"crypto:{coingecko_id}", result)
    return result


async def get_crypto_price_chf_async(coingecko_id: str) -> dict | None:
    """Async version of get_crypto_price_chf using httpx."""
    cache_key = f"crypto:{coingecko_id}"
    cached = cache.get(cache_key)
    if cached is not None:
        return cached

    try:
        url = f"{settings.coingecko_base_url}/simple/price"
        params = {"ids": coingecko_id, "vs_currencies": "chf", "include_24hr_change": "true"}
        data = await fetch_json_coingecko(url, params=params)
        if coingecko_id not in data:
            return None
        coin = data[coingecko_id]
        result = {
            "price": coin["chf"],
            "currency": "CHF",
            "change_pct": round(coin.get("chf_24h_change", 0), 2),
        }
        cache.set(cache_key, result)
        return result
    except Exception:
        logger.warning("Async crypto price fetch failed for %s", coingecko_id, exc_info=True)
        return await asyncio.to_thread(_crypto_price_from_db, coingecko_id)


def get_crypto_price_chf(coingecko_id: str) -> dict | None:
    """Sync wrapper — used from sync contexts (portfolio_service etc.)."""
    cache_key = f"crypto:{coingecko_id}"
    cached = cache.get(cache_key)
    if cached is not None:
        return cached

    # Don't block the event loop — Worker refreshes crypto prices every 60s
    if _in_event_loop():
        return _crypto_price_from_db(coingecko_id)

    try:
        import httpx
        url = f"{settings.coingecko_base_url}/simple/price"
        params = {"ids": coingecko_id, "vs_currencies": "chf", "include_24hr_change": "true"}
        with httpx.Client(timeout=10) as client:
            resp = client.get(url, params=params)
        resp.raise_for_status()
        data = resp.json()
        if coingecko_id not in data:
            return None
        coin = data[coingecko_id]
        result = {
            "price": coin["chf"],
            "currency": "CHF",
            "change_pct": round(coin.get("chf_24h_change", 0), 2),
        }
        cache.set(cache_key, result)
        return result
    except Exception:
        logger.warning("Sync crypto price fetch failed for %s", coingecko_id, exc_info=True)
        return _crypto_price_from_db(coingecko_id)


async def get_gold_price_chf_async() -> dict | None:
    """Async version of get_gold_price_chf using httpx."""
    cached = cache.get("gold_chf")
    if cached is not None:
        return cached

    try:
        since = int((time.time() - 7 * 86400) * 1000)
        url = f"https://fsapi.gold.org/api/goldprice/v11/chart/price/chf/oz/{since},"
        data = await fetch_json(url)
        prices = data["chartData"]["CHF"]
        if not prices:
            return None
        current = prices[-1][1]
        prev = prices[-2][1] if len(prices) > 1 else current
        change_pct = ((current / prev) - 1) * 100 if prev else 0
        result = {
            "price": round(current, 2),
            "currency": "CHF",
            "change_pct": round(change_pct, 2),
        }
        logger.info(f"Gold spot price: CHF {current:,.2f}/oz (Gold.org)")
        cache.set("gold_chf", result)
        return result
    except Exception as e:
        logger.warning(f"Gold.org API failed: {e}")
        return None


def get_gold_price_chf() -> dict | None:
    """Sync version — used from sync contexts (portfolio_service, cache_service threads)."""
    cached = cache.get("gold_chf")
    if cached is not None:
        return cached

    # Don't block the event loop — Worker refreshes gold prices every 60s
    if _in_event_loop():
        return None

    try:
        import httpx
        since = int((time.time() - 7 * 86400) * 1000)
        url = f"https://fsapi.gold.org/api/goldprice/v11/chart/price/chf/oz/{since},"
        with httpx.Client(timeout=10) as client:
            resp = client.get(url)
        resp.raise_for_status()
        data = resp.json()
        prices = data["chartData"]["CHF"]
        if not prices:
            return None
        current = prices[-1][1]
        prev = prices[-2][1] if len(prices) > 1 else current
        change_pct = ((current / prev) - 1) * 100 if prev else 0
        result = {
            "price": round(current, 2),
            "currency": "CHF",
            "change_pct": round(change_pct, 2),
        }
        logger.info(f"Gold spot price: CHF {current:,.2f}/oz (Gold.org)")
        cache.set("gold_chf", result)
        return result
    except Exception as e:
        logger.warning(f"Gold.org API failed: {e}")
        return None


def get_metal_price_chf(spot_ticker: str, fx_rates: dict | None = None) -> dict | None:
    """Live Spot-Preis in CHF fuer eine Edelmetall-Position.

    XAUCHF=X → Gold.org (nativ CHF).
    XAGCHF=X / XPTCHF=X / XPDCHF=X → yfinance-Futures (SI=F / PL=F / PA=F,
    in USD) × USDCHF=X.

    Liefert None, wenn weder die dedizierte Quelle noch die Futures+FX verfuegbar
    sind — Caller soll dann auf pos.current_price / cost_basis zurueckfallen.
    """
    if spot_ticker == "XAUCHF=X":
        return get_gold_price_chf()

    from services.precious_metals_service import get_metal_futures
    futures = get_metal_futures(spot_ticker)
    if not futures:
        return None
    yf_ticker, _currency = futures

    usd = get_stock_price(yf_ticker)
    if not usd:
        return None

    fx = (fx_rates or {}).get("USD") if fx_rates else None
    if fx is None:
        from services.cache_service import get_cached_price_sync
        cached_fx = get_cached_price_sync("USDCHF=X", fallback_days=5)
        fx = cached_fx["price"] if cached_fx else None
    if fx is None:
        return None

    return {
        "price": round(float(usd["price"]) * float(fx), 2),
        "currency": "CHF",
        "change_pct": usd.get("change_pct", 0),
    }


def get_vix() -> dict | None:
    cached = cache.get("vix")
    if cached is not None:
        return cached

    # DB cache
    from services.cache_service import get_cached_price_sync
    db_cached = get_cached_price_sync("^VIX", fallback_days=0)
    if db_cached and not db_cached.get("stale"):
        current = db_cached["price"]
        result = {
            "value": round(current, 2),
            "change": 0,
            "level": "low" if current < 15 else "normal" if current < 20 else "elevated" if current < 30 else "high",
        }
        cache.set("vix", result)
        return result

    try:
        data = yf_download(["^VIX"], period="5d", progress=False)
        if data.empty:
            return None
        close = data["Close"].squeeze()
        current = float(close.iloc[-1])
        prev = float(close.iloc[-2]) if len(close) > 1 else current
        result = {
            "value": round(current, 2),
            "change": round(current - prev, 2),
            "level": "low" if current < 15 else "normal" if current < 20 else "elevated" if current < 30 else "high",
        }
        cache.set("vix", result)
        return result
    except Exception:
        logger.warning("VIX fetch from yfinance failed", exc_info=True)

    # DB fallback
    db_fallback = get_cached_price_sync("^VIX", fallback_days=5)
    if db_fallback:
        current = db_fallback["price"]
        return {
            "value": round(current, 2),
            "change": 0,
            "level": "low" if current < 15 else "normal" if current < 20 else "elevated" if current < 30 else "high",
        }

    return None
