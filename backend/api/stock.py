import logging
from typing import Annotated

from fastapi import APIRouter, Depends, HTTPException, Query, Request
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from api.auth import limiter
from api.validation import CurrencyCode, MarketTicker, is_market_ticker
from auth import get_current_user
from constants.exchange_suffix import is_thin_venue
from constants.limits import RL_SEARCH, RL_TICKER_READ, RL_WRITE
from db import get_db
from models.position import Position
from models.user import User
from services.cache_service import has_recent_price
from services.stock_service import get_company_profile
from services.symbol_resolver_service import SymbolQuery, find_alternatives, user_slot
from yf_patch import yf_to_thread

logger = logging.getLogger(__name__)

router = APIRouter(prefix="/api/stock", tags=["stock"])


@router.get("/search")
@limiter.limit("30/minute")
async def search_ticker(
    request: Request,
    q: str = Query(..., min_length=1, max_length=30),
    db: AsyncSession = Depends(get_db),
    user: User = Depends(get_current_user),
) -> list[dict]:
    """Search for tickers: existing positions first, then yfinance lookup."""
    query = q.strip().upper()
    results: list[dict] = []
    seen: set[str] = set()

    # 1. Search existing positions (ticker or name match)
    from services.auth_service import escape_like
    search_term = f"%{escape_like(query)}%"
    pos_result = await db.execute(
        select(Position).where(
            Position.user_id == user.id,
            Position.ticker.ilike(search_term) | Position.name.ilike(search_term),
        ).limit(10)
    )
    for p in pos_result.scalars():
        results.append({
            "ticker": p.ticker,
            "name": p.name,
            "type": p.type.value,
            "currency": p.currency,
            "position_id": str(p.id),
            "is_existing": True,
        })
        seen.add(p.ticker.upper())

    # 2. yfinance search for new tickers (best-effort)
    if len(results) < 8:
        try:
            def _yf_search(q: str) -> list[dict]:
                from yf_patch import yf_search, yf_ticker_attr
                results = []
                try:
                    search = yf_search(q)
                    for quote in (search.quotes or [])[:8]:
                        symbol = quote.get("symbol", "")
                        if not symbol:
                            continue
                        results.append({
                            "ticker": symbol,
                            "name": quote.get("shortname") or quote.get("longname") or symbol,
                            "type": quote.get("quoteType", "EQUITY").lower(),
                            "exchange": quote.get("exchange", ""),
                        })
                except Exception:
                    logging.getLogger(__name__).debug(f"yfinance search failed for {q}, trying ticker fallback", exc_info=True)
                    # Fallback: try direct ticker lookup — nur fuer Eingaben in
                    # Ticker-Form, Freitext ("APPLE INC") ist kein Yahoo-Symbol.
                    if not is_market_ticker(q):
                        return results
                    try:
                        info = yf_ticker_attr(q, "info") or {}
                        if info.get("symbol"):
                            results.append({
                                "ticker": info["symbol"],
                                "name": info.get("shortName") or info.get("longName") or info["symbol"],
                                "type": info.get("quoteType", "EQUITY").lower(),
                                "exchange": info.get("exchange", ""),
                            })
                    except Exception:
                        logging.getLogger(__name__).debug(f"yfinance ticker fallback lookup failed for {q}", exc_info=True)
                return results

            # yf_to_thread: die Suche wartet am Ticker-Lock (eigener Pool).
            yf_results = await yf_to_thread(_yf_search, query)
            # Handelsplätze mit wenig Kursen zuletzt, sonst bleibt Yahoos Reihenfolge.
            for item in sorted(yf_results, key=lambda r: is_thin_venue(r["ticker"])):
                if item["ticker"].upper() not in seen:
                    # Map yfinance quoteType to our asset types
                    qt = item["type"].lower()
                    if qt == "etf":
                        asset_type = "etf"
                    elif qt in ("cryptocurrency", "crypto"):
                        asset_type = "crypto"
                    else:
                        asset_type = "stock"
                    results.append({
                        "ticker": item["ticker"],
                        "name": item["name"],
                        "type": asset_type,
                        "currency": None,  # will be resolved on selection
                        "position_id": None,
                        "is_existing": False,
                    })
                    seen.add(item["ticker"].upper())
        except Exception as e:
            logger.warning(f"yfinance search failed for {query}: {e}", exc_info=True)

    return results


@router.get("/{ticker}/price-check")
@limiter.limit(RL_SEARCH)
async def price_check(
    request: Request,
    ticker: MarketTicker,
    db: AsyncSession = Depends(get_db),
    user: User = Depends(get_current_user),
) -> dict:
    """Meldet, ob es für das Symbol einen aktuellen Tageskurs gibt (null = unbekannt)."""
    symbol = ticker.upper()
    return {"ticker": symbol, "has_recent_price": await has_recent_price(db, symbol)}


@router.get("/{ticker}/alternatives")
@limiter.limit(RL_WRITE)  # bis zu 16 Prüfungen bei Yahoo je Aufruf
async def alternatives(
    request: Request,
    ticker: MarketTicker,
    isin: str | None = Query(None, max_length=20),
    currency: Annotated[CurrencyCode | None, Query()] = None,
    name: str | None = Query(None, max_length=200),
    db: AsyncSession = Depends(get_db),
    user: User = Depends(get_current_user),
) -> dict:
    """Andere Symbole für denselben Titel, je mit aktuellem Kurs.

    Mit ``currency`` nur Symbole in dieser Währung.
    """
    symbol = ticker.upper()
    async with user_slot(db, user.id):
        found = await find_alternatives(db, SymbolQuery(symbol, isin, currency, name))
    return {"ticker": symbol, "alternatives": found}


@router.get("/{ticker}/profile")
@limiter.limit(RL_TICKER_READ)  # zwei Aufrufe je Detailseite, der Zähler gilt für alle Ticker
async def profile(request: Request, ticker: MarketTicker, user: User = Depends(get_current_user)):
    try:
        return await yf_to_thread(get_company_profile, ticker.upper())
    except Exception as e:
        logger.warning(f"Stock profile failed for {ticker}: {e}")
        raise HTTPException(status_code=502, detail="Profil konnte nicht geladen werden")
