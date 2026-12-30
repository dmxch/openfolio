"""Macro crash indicators: Shiller PE, Buffett Indicator, Unemployment, Yield Curve, VIX."""

import asyncio
import csv
import io
import logging
import math
from datetime import date, timedelta

from dateutils import utcnow

from sqlalchemy.ext.asyncio import AsyncSession

from config import settings
from db import async_session
from services import cache
from services.api_utils import fetch_json, fetch_text

logger = logging.getLogger(__name__)

# --- Thresholds ---
SHILLER_PE_GREEN = 20
SHILLER_PE_RED = 30
SHILLER_PE_HISTORICAL_AVG = 17.3

# Monatsdaten von Robert Shiller (shillerdata.com) als CSV, monatlich erneuert.
SHILLER_CSV_URL = "https://raw.githubusercontent.com/datasets/s-and-p-500/main/data/data.csv"
_SHILLER_BASIS_CACHE_KEY = "shiller_pe_basis"
# Je Monat ohne neue Basis weicht der umgerechnete Wert im Mittel 0.7% ab.
SHILLER_BASIS_MAX_AGE_DAYS = 120
# Grenzen gegen kaputte Quelldaten. PE10 lag seit 1881 zwischen 4.8 und 44.2.
SHILLER_PE_PLAUSIBLE = (3, 100)
SHILLER_PRICE_RATIO_PLAUSIBLE = (0.5, 2)
SHILLER_FALLBACK_MAX_AGE_DAYS = 35

BUFFETT_GREEN = 100
BUFFETT_RED = 150
BUFFETT_HISTORICAL_AVG = 120

YIELD_CURVE_GREEN = 0.5
YIELD_CURVE_RED = 0

VIX_GREEN = 20
VIX_RED = 30

UNEMPLOYMENT_LOOKBACK_MONTHS = 3

_FRED_URL = "https://api.stlouisfed.org/fred/series/observations"


def _get_fred_api_key() -> str | None:
    """Liefert den FRED API-Key fuer die globalen Makro-Abrufe.

    FRED-Indikatoren sind globale Marktdaten (Shiller PE, Buffett, Yield
    Curve, Unemployment, etc.), die fuer alle User identisch sind, und der
    Worker-Job zum Pre-Caching laeuft ohne User-Kontext. Es gilt deshalb der
    System-Key des Betreibers (FRED_SYSTEM_API_KEY), sonst der Key des
    aeltesten Admin-Kontos — nie der eines anderen Nutzers
    (`settings_service.get_system_api_key`).

    Bewusst ohne Cache: der entschluesselte Key gehoert nicht in Redis. Die
    Aufrufer cachen ihre Ergebnisse, der Key wird also nur bei einem
    Cache-Miss gelesen.
    """
    from services.settings_service import get_system_api_key_sync

    return get_system_api_key_sync("fred_api_key")


async def _fred_get(series_id: str, api_key: str | None = None) -> float | None:
    """Fetch latest value from FRED API."""
    if api_key is None:
        api_key = _get_fred_api_key()
    if not api_key:
        return None
    try:
        data = await fetch_json(
            _FRED_URL,
            params={
                "series_id": series_id,
                "api_key": api_key,
                "file_type": "json",
                "sort_order": "desc",
                "limit": 5,
            },
            timeout=10,
        )
        observations = data.get("observations", [])
        for obs in observations:
            val = obs.get("value", ".")
            if val != ".":
                return float(val)
        return None
    except Exception as e:
        logger.warning(f"FRED API failed for {series_id}: {e}")
        return None


async def _fred_get_with_date(series_id: str, api_key: str | None = None) -> tuple[float | None, str | None]:
    """Fetch latest value and its date from FRED API."""
    if api_key is None:
        api_key = _get_fred_api_key()
    if not api_key:
        return None, None
    try:
        data = await fetch_json(
            _FRED_URL,
            params={
                "series_id": series_id,
                "api_key": api_key,
                "file_type": "json",
                "sort_order": "desc",
                "limit": 5,
            },
            timeout=10,
        )
        observations = data.get("observations", [])
        for obs in observations:
            val = obs.get("value", ".")
            if val != ".":
                return float(val), obs.get("date")
        return None, None
    except Exception as e:
        logger.warning(f"FRED API failed for {series_id}: {e}")
        return None, None


async def _fred_find_last_change_date(series_id: str, api_key: str | None = None) -> str | None:
    """Find the date when the FRED series value last changed."""
    if api_key is None:
        api_key = _get_fred_api_key()
    if not api_key:
        return None
    try:
        data = await fetch_json(
            _FRED_URL,
            params={
                "series_id": series_id,
                "api_key": api_key,
                "file_type": "json",
                "sort_order": "desc",
                "limit": 90,
            },
            timeout=10,
        )
        observations = data.get("observations", [])
        values = [(obs.get("date"), obs.get("value", ".")) for obs in observations if obs.get("value", ".") != "."]
        if len(values) < 2:
            return values[0][0] if values else None
        current_val = values[0][1]
        prev_date = values[0][0]
        for date_str, val in values[1:]:
            if val != current_val:
                return prev_date  # Date of earliest observation with current value
            prev_date = date_str
        return values[-1][0]
    except Exception as e:
        logger.warning(f"FRED last change lookup failed for {series_id}: {e}")
        return None


async def _fred_get_series(series_id: str, limit: int = 6, api_key: str | None = None) -> list[float]:
    """Fetch recent values from FRED API for trend analysis."""
    if api_key is None:
        api_key = _get_fred_api_key()
    if not api_key:
        return []
    try:
        data = await fetch_json(
            _FRED_URL,
            params={
                "series_id": series_id,
                "api_key": api_key,
                "file_type": "json",
                "sort_order": "desc",
                "limit": limit,
            },
            timeout=10,
        )
        observations = data.get("observations", [])
        values = []
        for obs in observations:
            val = obs.get("value", ".")
            if val != ".":
                values.append(float(val))
        return values
    except Exception as e:
        logger.warning(f"FRED API series failed for {series_id}: {e}")
        return []


def _parse_shiller_basis(text: str) -> dict:
    """Letzter Monat mit PE10 und S&P-Stand aus dem CSV. Wirft ValueError ohne brauchbare Zeile."""
    def _positive(raw: str | None) -> float | None:
        try:
            number = float(raw or "")
        except ValueError:
            return None
        return number if math.isfinite(number) and number > 0 else None

    # Shiller traegt PE10 teils spaeter nach: die letzten Zeilen koennen leer sein.
    for row in reversed(list(csv.DictReader(io.StringIO(text)))):
        pe10, sp500 = _positive(row.get("PE10")), _positive(row.get("SP500"))
        if pe10 is None or sp500 is None:
            continue
        month = date.fromisoformat(row.get("Date") or "")
        age_days = (utcnow().date() - month).days
        if not 0 <= age_days <= SHILLER_BASIS_MAX_AGE_DAYS:
            raise ValueError(f"latest PE10 row is {age_days} days old")
        # Nicht auf eine aeltere Zeile ausweichen: ein unsinniger Wert spricht gegen die ganze Datei.
        if not SHILLER_PE_PLAUSIBLE[0] <= pe10 <= SHILLER_PE_PLAUSIBLE[1]:
            raise ValueError(f"implausible PE10 {pe10}")
        return {"pe10": pe10, "sp500": sp500, "month": month.isoformat()}
    raise ValueError("no row with PE10 and SP500")


async def _get_shiller_basis() -> dict:
    """Monatsbasis (PE10 und zugehoeriger S&P-Stand), 12 h gecacht."""
    cached = cache.get(_SHILLER_BASIS_CACHE_KEY)
    if cached is not None:
        return cached
    basis = _parse_shiller_basis(await fetch_text(SHILLER_CSV_URL, timeout=10))
    cache.set(_SHILLER_BASIS_CACHE_KEY, basis, ttl=12 * 3600)
    return basis


async def _load_last_shiller_pe() -> dict | None:
    """Letzter gespeicherter Wert, sofern er nicht zu alt ist."""
    from models.macro_indicator_cache import MacroIndicatorCache

    try:
        async with async_session() as db:
            row = await db.get(MacroIndicatorCache, "shiller_pe")
    except Exception as e:
        logger.warning(f"Loading last Shiller PE failed: {e}")
        return None
    if row is None or row.value is None:
        return None
    if utcnow() - row.fetched_at > timedelta(days=SHILLER_FALLBACK_MAX_AGE_DAYS):
        return None
    return {
        "value": float(row.value),
        "as_of": (row.raw_data or {}).get("as_of") or row.fetched_at.date().isoformat(),
        "is_fallback": True,
        "updated_at": row.fetched_at.isoformat(),
    }


async def _fetch_shiller_pe() -> dict | None:
    """Shiller PE auf den letzten gespeicherten S&P-Kurs umgerechnet.

    PE10 = realer Kurs / realer Zehnjahres-Durchschnittsgewinn. Der Nenner
    aendert sich je Monat nur um rund 0.5%, deshalb genuegt es, den Monatswert mit dem
    Kurs zu skalieren. Der Basiskurs stammt aus derselben CSV-Zeile: der
    neuste Monat ist dort ein einzelner Tageskurs, aeltere sind Durchschnitte.

    Ohne CSV oder Kurs und bei unplausiblen Zahlen gilt der letzte gespeicherte Wert (``is_fallback``).
    """
    from services.cache_service import get_cached_price_sync

    try:
        basis = await _get_shiller_basis()
        price = await asyncio.to_thread(get_cached_price_sync, "^GSPC", 5)
        if not price:
            raise ValueError("no recent ^GSPC price in cache")
        ratio = price["price"] / basis["sp500"]
        if not SHILLER_PRICE_RATIO_PLAUSIBLE[0] <= ratio <= SHILLER_PRICE_RATIO_PLAUSIBLE[1]:
            # Sonst bliebe ein falscher S&P-Stand bis zu 12 h haengen, auch wenn die Quelle ihn korrigiert.
            cache.delete(_SHILLER_BASIS_CACHE_KEY)
            raise ValueError(f"implausible price ratio {ratio:.3f}")
        return {
            "value": basis["pe10"] * ratio,
            "as_of": price["date"],
            "is_fallback": False,
            "updated_at": utcnow().isoformat(),
        }
    except Exception as e:
        logger.warning(f"Shiller PE fetch failed: {e}")
        return await _load_last_shiller_pe()


def _compute_status(value: float | None, green_threshold, red_threshold, invert: bool = False) -> str:
    """Determine traffic light status. invert=True means lower is worse (e.g. yield curve)."""
    if value is None:
        return "unavailable"
    if not invert:
        if value < green_threshold:
            return "green"
        elif value <= red_threshold:
            return "yellow"
        else:
            return "red"
    else:
        if value > green_threshold:
            return "green"
        elif value >= red_threshold:
            return "yellow"
        else:
            return "red"


def _unemployment_status(values: list[float]) -> tuple[str, str]:
    """Determine unemployment trend from recent values (newest first)."""
    if len(values) < UNEMPLOYMENT_LOOKBACK_MONTHS:
        return "unavailable", "Keine Daten"
    newest = values[0]
    oldest = values[UNEMPLOYMENT_LOOKBACK_MONTHS - 1]
    diff = newest - oldest
    if diff > 0.3:
        return "red", "Steigend"
    elif diff < -0.3:
        return "green", "Fallend"
    else:
        return "yellow", "Stabil"


STATUS_LABELS = {
    "green": "Normal",
    "yellow": "Warnung",
    "red": "Gefahr",
    "unavailable": "Keine Daten",
}

# Bewertungs-Indikatoren sind strukturell-langsam (mean-reverting ueber Jahre) und
# bestimmen NICHT das taktische Risk-On/Off — sonst stuende ein teurer Markt quasi
# permanent auf "Risk Off". Sie werden separat als Kontext-Badge gefuehrt.
VALUATION_INDICATORS = frozenset({"shiller_pe", "buffett_indicator"})


def _summarize_indicators(indicators: list[dict]) -> dict:
    """Teilt Indikatoren in taktische RISK-Treiber und BEWERTUNG und leitet zwei
    getrennte Ampeln ab. Rein (kein I/O) — testbar ohne Netzwerk.

    - overall_/risk_*: nur Risk-Treiber (VIX, Credit, Zinskurve, Arbeitslosigkeit).
      `orange` (erhoehter Credit-Stress) zaehlt wie `red`. red>=2 -> Risk Off;
      red==1 ODER yellow>=2 -> Vorsicht; sonst Risk On.
    - valuation_*: Shiller PE + Buffett als eigenes Kontext-Signal (kippt das
      Risk-Klima NICHT). 2 rot -> Stark ueberbewertet; 1 rot -> Ueberbewertet;
      gelb -> Erhoeht; sonst Fair bewertet.

    Mutiert jedes Indikator-Dict um ein `group`-Feld ("risk"|"valuation").
    """
    for ind in indicators:
        ind["group"] = "valuation" if ind.get("name") in VALUATION_INDICATORS else "risk"

    risk_inds = [i for i in indicators if i["group"] == "risk"]
    val_inds = [i for i in indicators if i["group"] == "valuation"]

    # Counts der Risk-Treiber: red_count zaehlt nur LITERALE rote Indikatoren, damit
    # die Anzeige ("N rot") mit den roten Badges zusammenpasst. orange (erhoehter
    # Credit-Stress, 5-7%) wird separat gezaehlt; fuer die ENTSCHEIDUNG eskaliert es
    # aber wie rot (risk_critical).
    red_count = sum(1 for i in risk_inds if i["status"] == "red")
    orange_count = sum(1 for i in risk_inds if i["status"] == "orange")
    yellow_count = sum(1 for i in risk_inds if i["status"] == "yellow")
    green_count = sum(1 for i in risk_inds if i["status"] == "green")
    # unavailable_count bewusst ueber ALLE Indikatoren (auch Bewertung): steuert den
    # FRED-Key-Hinweis, der auch fuer fehlende CAPE/Buffett-Daten gilt (anderer Nenner).
    unavailable_count = sum(1 for i in indicators if i["status"] == "unavailable")

    risk_critical = red_count + orange_count
    if risk_critical >= 2:
        overall_status, overall_label = "red", "Risk Off"
    elif risk_critical == 1 or yellow_count >= 2:
        overall_status, overall_label = "yellow", "Vorsicht"
    else:
        overall_status, overall_label = "green", "Risk On"

    # Bewertung (separates Kontext-Badge)
    val_red = sum(1 for i in val_inds if i["status"] == "red")
    val_yellow = sum(1 for i in val_inds if i["status"] == "yellow")
    val_available = [i for i in val_inds if i["status"] != "unavailable"]
    if val_red >= 2:
        valuation_status, valuation_label = "red", "Stark überbewertet"
    elif val_red == 1:
        valuation_status, valuation_label = "orange", "Überbewertet"
    elif val_yellow >= 1:
        valuation_status, valuation_label = "yellow", "Erhöht"
    elif val_available:
        valuation_status, valuation_label = "green", "Fair bewertet"
    else:
        valuation_status, valuation_label = "unavailable", "Keine Daten"

    return {
        # overall_* == Risk-Treiber (Bewertung ausgenommen) — bestimmt das Risk-Klima
        "overall_status": overall_status,
        "overall_label": overall_label,
        "risk_status": overall_status,
        "risk_label": overall_label,
        "green_count": green_count,
        "yellow_count": yellow_count,
        "red_count": red_count,
        "orange_count": orange_count,
        "unavailable_count": unavailable_count,
        # Bewertung — separates Kontext-Signal, flippt das Risk-Klima NICHT
        "valuation_status": valuation_status,
        "valuation_label": valuation_label,
        "valuation_red_count": val_red,
    }


_MACRO_CACHE_KEY = "macro_indicators"
# Ein Abruf je Prozess: ohne Lock startet bei kaltem Cache jeder gleichzeitige
# Request dieselben sieben externen Abrufe.
_fetch_lock = asyncio.Lock()


async def fetch_all_indicators() -> dict:
    """Fetch all 5 macro indicators and return structured response."""
    cached = cache.get(_MACRO_CACHE_KEY)
    if cached is not None:
        return cached

    async with _fetch_lock:
        # Zweiter Blick: wer auf das Lock gewartet hat, findet das Ergebnis des Vorgaengers.
        cached = cache.get(_MACRO_CACHE_KEY)
        if cached is not None:
            return cached
        return await _fetch_all_indicators_uncached()


async def _fetch_all_indicators_uncached() -> dict:
    """Fetch every source, build the response and cache it."""
    # Load FRED API key once and fire all HTTP calls in parallel
    api_key = _get_fred_api_key()

    from services.price_service import get_vix

    results = await asyncio.gather(
        _fetch_shiller_pe(),
        _fred_get("NCBEILQ027S", api_key),
        _fred_get("GDP", api_key),
        _fred_get_series("UNRATE", 6, api_key),
        _fred_get("T10Y2Y", api_key),
        asyncio.to_thread(get_vix),
        _fred_get("BAMLH0A0HYM2", api_key),
        return_exceptions=True,
    )

    def _safe_result(r, default=None):
        return default if isinstance(r, Exception) else r

    shiller = _safe_result(results[0]) or {}
    shiller_pe = shiller.get("value")
    mktcap_millions = _safe_result(results[1])
    gdp_billions = _safe_result(results[2])
    unemployment_values = _safe_result(results[3], [])
    yield_spread = _safe_result(results[4])
    vix_data = _safe_result(results[5])
    credit_spread = _safe_result(results[6])

    for i, r in enumerate(results):
        if isinstance(r, Exception):
            logger.warning(f"Macro indicator fetch #{i} failed: {r}")

    indicators = []

    # 1. Shiller PE (CAPE)
    shiller_status = _compute_status(shiller_pe, SHILLER_PE_GREEN, SHILLER_PE_RED)
    shiller_label = "Stark überbewertet" if shiller_status == "red" else "Überbewertet" if shiller_status == "yellow" else "Keine Daten" if shiller_status == "unavailable" else "Normal"
    indicators.append({
        "name": "shiller_pe",
        "label": "Shiller PE (CAPE)",
        "value": round(shiller_pe, 2) if shiller_pe else None,
        "unit": "",
        "status": shiller_status,
        "status_label": shiller_label,
        "description": "Zyklisch bereinigtes KGV des S&P 500",
        "thresholds": {"green": f"<{SHILLER_PE_GREEN}", "yellow": f"{SHILLER_PE_GREEN}-{SHILLER_PE_RED}", "red": f">{SHILLER_PE_RED}"},
        "historical_avg": SHILLER_PE_HISTORICAL_AVG,
        "source": "Robert Shiller (via DataHub), S&P-Kurs von Yahoo Finance",
        # Datum des Kurses hinter dem Wert; is_fallback = letzter gespeicherter Wert
        "as_of": shiller.get("as_of"),
        "is_fallback": shiller.get("is_fallback", False),
        "updated_at": shiller.get("updated_at") or utcnow().isoformat(),
    })

    # 2. Buffett Indicator (Total Market Cap / GDP)
    buffett_value = None
    if mktcap_millions is not None and gdp_billions is not None and gdp_billions > 0:
        mktcap_billions = mktcap_millions / 1000
        buffett_value = round((mktcap_billions / gdp_billions) * 100, 1)
        logger.info(f"Buffett Indicator: mktcap={mktcap_millions}M, gdp={gdp_billions}B → {buffett_value}%")
    else:
        logger.warning(f"Buffett Indicator unavailable: mktcap={mktcap_millions}, gdp={gdp_billions}")
    buffett_status = _compute_status(buffett_value, BUFFETT_GREEN, BUFFETT_RED)
    buffett_label = "Stark überbewertet" if buffett_status == "red" else "Überbewertet" if buffett_status == "yellow" else "Keine Daten" if buffett_status == "unavailable" else "Normal"
    indicators.append({
        "name": "buffett_indicator",
        "label": "Buffett Indicator",
        "value": buffett_value,
        "unit": "%",
        "status": buffett_status,
        "status_label": buffett_label,
        "description": "Marktkapitalisierung / BIP der USA",
        "thresholds": {"green": f"<{BUFFETT_GREEN}%", "yellow": f"{BUFFETT_GREEN}-{BUFFETT_RED}%", "red": f">{BUFFETT_RED}%"},
        "historical_avg": BUFFETT_HISTORICAL_AVG,
        "source": "FRED (NCBEILQ027S / GDP)",
        "updated_at": utcnow().isoformat(),
    })

    # 3. Unemployment Rate (Trend)
    current_unemployment = unemployment_values[0] if unemployment_values else None
    unemp_status, unemp_trend = _unemployment_status(unemployment_values)
    indicators.append({
        "name": "unemployment",
        "label": "Arbeitslosenquote",
        "value": current_unemployment,
        "unit": "%",
        "status": unemp_status,
        "status_label": unemp_trend,
        "description": "US-Arbeitslosenquote (3-Monats-Trend)",
        "thresholds": {"green": "Fallend", "yellow": "Stabil", "red": "Steigend (3M-Trend)"},
        "historical_avg": 5.7,
        "source": "FRED (UNRATE)",
        "updated_at": utcnow().isoformat(),
    })

    # 4. Yield Curve (10Y-2Y Treasury Spread)
    yield_status = _compute_status(yield_spread, YIELD_CURVE_GREEN, YIELD_CURVE_RED, invert=True)
    if yield_status == "red":
        yield_label = "Invertiert"
    elif yield_status == "yellow":
        yield_label = "Flach"
    elif yield_status == "unavailable":
        yield_label = "Keine Daten"
    else:
        yield_label = "Normal"
    indicators.append({
        "name": "yield_curve",
        "label": "Zinsstruktur (10Y-2Y)",
        "value": round(yield_spread, 2) if yield_spread is not None else None,
        "unit": "%",
        "status": yield_status,
        "status_label": yield_label,
        "description": "Spread zwischen 10-jähriger und 2-jähriger US-Staatsanleihe",
        "thresholds": {"green": ">0.5% (normal)", "yellow": "0-0.5% (flach)", "red": "<0% (invertiert)"},
        "historical_avg": 1.0,
        "source": "FRED (T10Y2Y)",
        "updated_at": utcnow().isoformat(),
    })

    # 5. VIX
    vix_value = vix_data.get("value") if vix_data else None
    vix_status = _compute_status(vix_value, VIX_GREEN, VIX_RED)
    if vix_status == "red":
        vix_label = "Panik"
    elif vix_status == "yellow":
        vix_label = "Erhöht"
    elif vix_status == "unavailable":
        vix_label = "Keine Daten"
    else:
        vix_label = "Niedrig"
    indicators.append({
        "name": "vix",
        "label": "VIX",
        "value": round(vix_value, 1) if vix_value is not None else None,
        "unit": "",
        "status": vix_status,
        "status_label": vix_label,
        "description": "CBOE Volatility Index — Angstbarometer des Marktes",
        "thresholds": {"green": f"<{VIX_GREEN}", "yellow": f"{VIX_GREEN}-{VIX_RED}", "red": f">{VIX_RED}"},
        "historical_avg": 19.5,
        "source": "Yahoo Finance (^VIX)",
        "updated_at": utcnow().isoformat(),
    })

    # 6. Credit Spread (High Yield)
    if credit_spread is not None:
        if credit_spread < 3.0:
            cs_status = "green"
            cs_label = "Niedrig"
        elif credit_spread <= 5.0:
            cs_status = "yellow"
            cs_label = "Normal"
        elif credit_spread <= 7.0:
            cs_status = "orange"
            cs_label = "Erhöht"
        else:
            cs_status = "red"
            cs_label = "Stress"
    else:
        cs_status = "unavailable"
        cs_label = "Keine Daten"
    indicators.append({
        "name": "credit_spread",
        "label": "Credit Spread (High Yield)",
        "value": round(credit_spread, 2) if credit_spread is not None else None,
        "unit": "%",
        "status": cs_status,
        "status_label": cs_label,
        "description": "ICE BofA US High Yield Spread",
        "thresholds": {"green": "<3%", "yellow": "3-5%", "orange": "5-7%", "red": ">7%"},
        "historical_avg": 4.5,
        "source": "FRED (BAMLH0A0HYM2)",
        "updated_at": utcnow().isoformat(),
    })

    result = {
        "indicators": indicators,
        **_summarize_indicators(indicators),
        "gate_passed": None,  # Will be set by macro_gate_service
        "updated_at": utcnow().isoformat(),
    }

    # Cache for 15 minutes (VIX refreshes most frequently)
    cache.set(_MACRO_CACHE_KEY, result, ttl=900)
    return result


async def fetch_extra_indicators() -> list[dict]:
    """Fetch additional market indicators (oil, fed rate, USD/CHF) — not part of macro gate."""
    cache_key = "extra_indicators"
    cached = cache.get(cache_key)
    if cached is not None:
        return cached

    from services.price_service import get_stock_price

    # Fire all independent calls in parallel
    api_key = _get_fred_api_key()

    results = await asyncio.gather(
        asyncio.to_thread(get_stock_price, "CL=F"),
        asyncio.to_thread(get_stock_price, "BZ=F"),
        _fred_get_with_date("DFF", api_key),
        _fred_find_last_change_date("DFF", api_key),
        asyncio.to_thread(get_stock_price, "USDCHF=X"),
        return_exceptions=True,
    )

    def _safe(r, default=None):
        return default if isinstance(r, Exception) else r

    oil = _safe(results[0])
    brent = _safe(results[1])
    fed_result = _safe(results[2], (None, None))
    fed_rate, fed_date = fed_result if isinstance(fed_result, tuple) else (None, None)
    last_change = _safe(results[3])
    usdchf = _safe(results[4])

    for i, r in enumerate(results):
        if isinstance(r, Exception):
            logger.warning(f"Extra indicator fetch #{i} failed: {r}")

    indicators = []

    # 1. Oil Price (WTI Crude)
    wti_price = None
    if oil:
        wti_price = round(oil["price"], 2)
        indicators.append({
            "name": "oil_wti",
            "label": "Öl (WTI)",
            "value": wti_price,
            "unit": " USD",
            "change_pct": oil.get("change_pct", 0),
            "source": "Yahoo Finance (CL=F)",
            "updated_at": utcnow().isoformat(),
        })
    else:
        indicators.append({
            "name": "oil_wti",
            "label": "Öl (WTI)",
            "value": None,
            "unit": " USD",
            "change_pct": None,
            "source": "Yahoo Finance (CL=F)",
            "updated_at": utcnow().isoformat(),
        })

    # 1b. Oil Price (Brent Crude)
    brent_price = None
    if brent:
        brent_price = round(brent["price"], 2)
        indicators.append({
            "name": "oil_brent",
            "label": "Öl (Brent)",
            "value": brent_price,
            "unit": " USD",
            "change_pct": brent.get("change_pct", 0),
            "source": "Yahoo Finance (BZ=F)",
            "updated_at": utcnow().isoformat(),
        })
    else:
        indicators.append({
            "name": "oil_brent",
            "label": "Öl (Brent)",
            "value": None,
            "unit": " USD",
            "change_pct": None,
            "source": "Yahoo Finance (BZ=F)",
            "updated_at": utcnow().isoformat(),
        })

    # 1c. WTI-Brent Spread
    if wti_price and brent_price:
        spread_value = round(brent_price - wti_price, 2)
        spread_pct = round((spread_value / wti_price) * 100, 2)
        if spread_value < 0 or spread_value > 10:
            spread_status = "red"
        elif spread_value > 5:
            spread_status = "yellow"
        else:
            spread_status = "green"
        indicators.append({
            "name": "oil_spread",
            "label": "WTI-Brent Spread",
            "value": spread_value,
            "unit": " USD",
            "spread_pct": spread_pct,
            "status": spread_status,
            "source": "Berechnet (BZ=F − CL=F)",
            "updated_at": utcnow().isoformat(),
        })

    # 2. Fed Funds Rate (FRED DFF)
    indicators.append({
        "name": "fed_funds_rate",
        "label": "Fed Funds Rate",
        "value": round(fed_rate, 2) if fed_rate is not None else None,
        "unit": "%",
        "change_pct": None,
        "last_change_date": last_change,
        "source": "FRED (DFF)",
        "updated_at": utcnow().isoformat(),
    })

    # 3. USD/CHF
    if usdchf:
        indicators.append({
            "name": "usd_chf",
            "label": "USD/CHF",
            "value": round(usdchf["price"], 4),
            "unit": "",
            "change_pct": usdchf.get("change_pct", 0),
            "source": "Yahoo Finance (USDCHF=X)",
            "updated_at": utcnow().isoformat(),
        })
    else:
        indicators.append({
            "name": "usd_chf",
            "label": "USD/CHF",
            "value": None,
            "unit": "",
            "change_pct": None,
            "source": "Yahoo Finance (USDCHF=X)",
            "updated_at": utcnow().isoformat(),
        })

    cache.set(cache_key, indicators, ttl=900)
    return indicators


def get_indicator(name: str) -> dict | None:
    """Get a single indicator by name from cached data.

    Returns cached data only — does not trigger a fetch.
    The async fetch_all_indicators() populates this cache.
    """
    cached = cache.get("macro_indicators")
    if cached is None:
        return None
    for ind in cached.get("indicators", []):
        if ind["name"] == name:
            return ind
    return None


def get_cached_indicators() -> dict | None:
    """Return cached macro indicators without fetching (for sync callers)."""
    return cache.get("macro_indicators")


async def persist_indicators_async(db: AsyncSession) -> None:
    """Fetch and persist all indicators to DB cache."""
    from models.macro_indicator_cache import MacroIndicatorCache

    data = await fetch_all_indicators()
    now = utcnow()

    for ind in data.get("indicators", []):
        ttl_hours = 1 if ind["name"] == "vix" else 24
        expires = now + timedelta(hours=ttl_hours)

        existing = await db.get(MacroIndicatorCache, ind["name"])
        # Der gespeicherte Shiller PE ist der Rueckfall bei einem Ausfall: ein
        # leerer oder selbst zurueckgefallener Wert darf ihn weder ersetzen noch verjuengen.
        if existing and ind["name"] == "shiller_pe" and (ind["value"] is None or ind.get("is_fallback")):
            continue
        if existing:
            existing.value = ind["value"]
            existing.status = ind["status"]
            existing.raw_data = ind
            existing.fetched_at = now
            existing.expires_at = expires
        else:
            entry = MacroIndicatorCache(
                indicator=ind["name"],
                value=ind["value"],
                status=ind["status"],
                raw_data=ind,
                fetched_at=now,
                expires_at=expires,
            )
            db.add(entry)

    await db.commit()
    logger.info(f"Persisted {len(data.get('indicators', []))} macro indicators to DB")
