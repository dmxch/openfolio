"""Findet zu einem Wertpapier ein Yahoo-Symbol mit aktuellem Kurs in der richtigen Währung.

Ein Titel hat an jeder Börse ein eigenes Symbol, und Yahoo führt nicht alle. Broker-
Dateien und die Ticker-Suche liefern deshalb Symbole ohne Kurs. Schwerer zu bemerken ist
ein Symbol mit Kurs in fremder Währung: Die Bewertung rechnet Stück × Kurs × FX der
POSITIONSwährung (Invariante #1), ein GBP-Kurs zählt bei einer CHF-Position als CHF.

Darum gilt ein Symbol hier nur als passend, wenn es einen aktuellen Tageskurs hat UND in
der Währung der Position notiert.
"""
from __future__ import annotations

import asyncio
import logging
import re
import time
import uuid
from collections.abc import AsyncIterator
from contextlib import asynccontextmanager
from dataclasses import dataclass, replace
from datetime import date, datetime, timedelta

from fastapi import HTTPException
from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession

from api.validation import is_market_ticker
from constants.exchange_suffix import BLOOMBERG_COMPOSITE_SUFFIX, CURRENCY_SUFFIXES, is_thin_venue, split_suffix
from dateutils import utcnow
from models.position import AssetType, Position, has_manual_price
from models.price_cache import PriceCache
from services import cache
from services.api_utils import get_async_client
from services.cache_service import _quote_currency, has_recent_price
from services.etf_adapters._resolve import OPENFIGI_URL
from services.portfolio_service import release_db_connection
from yf_patch import yf_search, yf_to_thread

logger = logging.getLogger(__name__)

RESOLVABLE_TYPES = frozenset({AssetType.stock, AssetType.etf, AssetType.bond})

_ISIN_RE = re.compile(r"^[A-Z]{2}[A-Z0-9]{9}[0-9]$")
# «UCITS», auch abgeschnitten: Danach folgen nur noch Anteilsklasse und Füllwörter.
_UCITS_RE = re.compile(r"UC(I(TS?)?)?", re.IGNORECASE)

# Jede Prüfung kostet bis zu zwei Yahoo-Abrufe hinter einem gemeinsamen Lock.
MAX_CHECKS_PER_SYMBOL = 8
MAX_ALTERNATIVES = 5
# Unter dem proxy_read_timeout von nginx (120 s).
RESOLVE_BUDGET_S = 45.0
# Reserve für den letzten Titel, der kurz vor Ablauf des Budgets beginnt.
_SLOT_TTL_S = 180
_SLOT_WAIT_S = 20.0
_CURRENCY_TIMEOUT_S = 10.0
_SEARCH_TIMEOUT_S = 10.0
_SEARCH_TTL_S = 3600
_FIGI_TTL_S = 30 * 86400
_FIGI_JOBS_PER_REQUEST = 10

# Vom Worker täglich erneuert; die Reserve überbrückt einen ausgefallenen Lauf.
_LISTING_CURRENCY_TTL_S = 8 * 86400
_WARM_PAUSE_S = 0.5

_STALE_AFTER_DAYS = 5
# Frisch angelegte Positionen holen ihren Kurs gerade erst.
_NEW_POSITION_GRACE = timedelta(minutes=30)


@dataclass(frozen=True)
class SymbolQuery:
    ticker: str
    isin: str | None = None
    currency: str | None = None
    name: str | None = None


@dataclass(frozen=True)
class Candidate:
    symbol: str
    name: str | None
    # True: über die ISIN gefunden, also sicher dasselbe Wertpapier. False: nur
    # Kürzel oder Name passen, das muss der Nutzer bestätigen.
    same_security: bool


def _clean_isin(query: SymbolQuery) -> str | None:
    """ISIN der Anfrage. Yahoo nutzt sie bei manchen Handelsplätzen auch als Symbol."""
    for value in (query.isin, split_suffix(query.ticker)[0]):
        value = (value or "").strip().upper()
        if _ISIN_RE.fullmatch(value):
            return value
    return None


def _clean_currency(currency: str | None) -> str | None:
    """Pence-Schreibweisen gelten als GBP: Kurse stehen nach dem Abruf in Pfund."""
    if not currency:
        return None
    return "GBP" if currency in ("GBp", "GBX", "GBx") else currency.upper()


async def _listing_currency(symbol: str) -> str | None:
    try:
        currency = await asyncio.wait_for(yf_to_thread(_quote_currency, symbol), timeout=_CURRENCY_TIMEOUT_S)
    except Exception:
        logger.warning("Quote currency lookup failed for %s", symbol, exc_info=True)
        return None
    return _clean_currency(currency)


async def check_symbol(db: AsyncSession, symbol: str, currency: str | None) -> tuple[str, str | None]:
    """(Status, Notierungswährung) eines Symbols.

    Status: ``ok``, ``no_price``, ``currency_mismatch`` oder ``unknown`` (Yahoo hat nicht
    geantwortet; das ist kein Befund über das Symbol).
    """
    if not is_market_ticker(symbol):
        return "no_price", None
    recent = await has_recent_price(db, symbol)
    if recent is None:
        return "unknown", None
    if not recent:
        return "no_price", None
    listed_in = await _listing_currency(symbol)
    if listed_in is None:
        return "unknown", None
    if currency and listed_in != currency:
        return "currency_mismatch", listed_in
    return "ok", listed_in


# --- Kandidaten ---


async def _yahoo_search(text: str) -> list[tuple[str, str | None]]:
    """(Symbol, Name) aus der Yahoo-Suche. Leer bei einem Fehler, der wird nicht gecacht."""
    key = f"symbol_search:{text.upper()}"
    known = cache.get(key)
    if known is not None:
        return [tuple(hit) for hit in known]

    def _search() -> list[tuple[str, str | None]]:
        return [
            (q["symbol"], q.get("shortname") or q.get("longname"))
            for q in (yf_search(text).quotes or [])
            if q.get("symbol")
        ]

    try:
        hits = await asyncio.wait_for(yf_to_thread(_search), timeout=_SEARCH_TIMEOUT_S)
    except Exception:
        logger.warning("Yahoo symbol search failed", exc_info=True)
        return []
    cache.set(key, hits, ttl=_SEARCH_TTL_S)
    return hits


async def _figi_listings(isins: list[str]) -> dict[str, list[str]]:
    """ISIN -> Yahoo-Symbole aller Börsen, die OpenFIGI für das Wertpapier nennt."""
    found: dict[str, list[str]] = {}
    missing: list[str] = []
    for isin in dict.fromkeys(isins):
        known = cache.get(f"figi:listings:{isin}")
        if known is None:
            missing.append(isin)
        else:
            found[isin] = known
    for start in range(0, len(missing), _FIGI_JOBS_PER_REQUEST):
        batch = missing[start:start + _FIGI_JOBS_PER_REQUEST]
        try:
            resp = await get_async_client().post(
                OPENFIGI_URL, json=[{"idType": "ID_ISIN", "idValue": isin} for isin in batch], timeout=10,
            )
            resp.raise_for_status()
            answers = resp.json()
        except Exception as exc:
            # Rate-Limit oder Ausfall: Die Yahoo-Suche liefert weiter Kandidaten.
            logger.warning("OpenFIGI listing lookup failed for %d ISINs: %s", len(batch), exc)
            break
        for isin, answer in zip(batch, answers):
            symbols: list[str] = []
            for record in answer.get("data") or []:
                suffix = BLOOMBERG_COMPOSITE_SUFFIX.get(record.get("exchCode"))
                local = (record.get("ticker") or "").strip().replace("/", "-")
                if suffix is not None and is_market_ticker(local + suffix):
                    symbols.append(local + suffix)
            found[isin] = list(dict.fromkeys(symbols))
            if "error" in answer:
                continue  # Störung bei OpenFIGI, kein Befund: nicht 30 Tage merken
            cache.set(f"figi:listings:{isin}", found[isin], ttl=_FIGI_TTL_S)
    return found


def _rank(candidate: Candidate, base: str, currency: str | None) -> tuple:
    """Zuerst übliche Börsen der Währung, dann das gleiche Kürzel, dann das kürzere."""
    local, suffix = split_suffix(candidate.symbol)
    preferred = CURRENCY_SUFFIXES.get(currency or "CHF", ())
    return (
        not candidate.same_security,
        is_thin_venue(candidate.symbol),
        preferred.index(suffix) if suffix in preferred else len(preferred),
        local.upper() != base.upper(),
        len(local),
    )


def _name_queries(name: str | None) -> list[str]:
    """Suchtexte aus einem Namen. Yahoo kürzt Namen auf 30 Zeichen und findet sie mit dem
    abgeschnittenen Rest oder dem Namen des Anbieters oft selbst nicht."""
    words = (name or "").split()
    cut = next((i for i, word in enumerate(words) if i and _UCITS_RE.fullmatch(word)), len(words))
    words = words[:cut]
    if not words:
        return []
    queries = [" ".join(words)]
    if len(words) > 2:
        queries.append(" ".join(words[1:]))
    return queries


async def _candidates_by_isin(query: SymbolQuery, listings: dict[str, list[str]]) -> list[Candidate]:
    isin = _clean_isin(query)
    if not isin:
        return []
    hits = {symbol: name for symbol, name in await _yahoo_search(isin)}
    for symbol in listings.get(isin, []):
        hits.setdefault(symbol, None)
    return [Candidate(symbol, name, True) for symbol, name in hits.items()]


async def _candidates_by_text(query: SymbolQuery) -> list[Candidate]:
    base, _ = split_suffix(query.ticker)
    hits: dict[str, str | None] = {}
    for text in [base, *_name_queries(query.name)]:
        for symbol, name in await _yahoo_search(text):
            hits.setdefault(symbol, name)
    for suffix in CURRENCY_SUFFIXES.get(query.currency or "", ()):
        if is_market_ticker(base + suffix):
            hits.setdefault(base + suffix, None)
    return [Candidate(symbol, name, False) for symbol, name in hits.items()]


async def _matching(
    db: AsyncSession, query: SymbolQuery, candidates: list[Candidate], seen: set[str], deadline: float, *, limit: int,
) -> list[dict]:
    """Die passenden unter den Kandidaten, beste zuerst."""
    base, _ = split_suffix(query.ticker)
    found: list[dict] = []
    for candidate in sorted(candidates, key=lambda c: _rank(c, base, query.currency)):
        if len(found) >= limit or len(seen) > MAX_CHECKS_PER_SYMBOL or time.monotonic() > deadline:
            break
        if candidate.symbol.upper() in seen:
            continue
        seen.add(candidate.symbol.upper())
        status, listed_in = await check_symbol(db, candidate.symbol, query.currency)
        if status == "ok":
            found.append({
                "symbol": candidate.symbol,
                "name": candidate.name,
                "currency": listed_in,
                "same_security": candidate.same_security,
            })
    return found


async def _alternatives(
    db: AsyncSession, query: SymbolQuery, listings: dict[str, list[str]], deadline: float, *, limit: int,
) -> list[dict] | None:
    """None, wenn die Zeit ohne Treffer ablief. Das heisst nicht, dass es keinen gibt."""
    if time.monotonic() > deadline:
        return None
    seen = {query.ticker.upper()}
    by_isin = await _candidates_by_isin(query, listings)
    found = await _matching(db, query, by_isin, seen, deadline, limit=limit)
    if not found and time.monotonic() < deadline:
        # Eigenes Kontingent: Viele tote ISIN-Treffer sollen die Namenssuche nicht verhindern.
        seen = {query.ticker.upper()}
        tried = {c.symbol for c in by_isin}
        by_text = [c for c in await _candidates_by_text(query) if c.symbol not in tried]
        found = await _matching(db, query, by_text, seen, deadline, limit=limit)
        # Die Namenssuche findet auch verwandte Fonds. Gibt es das gleiche Kürzel an einer
        # anderen Börse, wären sie nur eine Einladung zur Verwechslung.
        base = split_suffix(query.ticker)[0].upper()
        found = [hit for hit in found if split_suffix(hit["symbol"])[0].upper() == base] or found
    return None if not found and time.monotonic() > deadline else found


def _normalized(query: SymbolQuery) -> SymbolQuery:
    return replace(query, ticker=query.ticker.strip(), currency=_clean_currency(query.currency))


async def find_alternatives(db: AsyncSession, query: SymbolQuery) -> list[dict]:
    """Andere Symbole für denselben Titel, je mit aktuellem Kurs und passender Währung.

    Ohne ``currency`` zählt jede Währung. ``same_security`` ist nur bei einem Treffer
    über die ISIN wahr. Rollt ``db`` zurück (siehe has_recent_price).
    """
    query = _normalized(query)
    deadline = time.monotonic() + RESOLVE_BUDGET_S
    isin = _clean_isin(query)
    listings = await _figi_listings([isin]) if isin else {}
    found = await _alternatives(db, query, listings, deadline, limit=MAX_ALTERNATIVES)
    if found is None:
        raise HTTPException(503, "Die Suche nach Handelsplätzen dauert zu lange. Versuche es später noch einmal.")
    return found


async def resolve_symbols(db: AsyncSession, queries: list[SymbolQuery]) -> list[dict]:
    """Prüft die Symbole eines Imports und ersetzt unpassende, wenn das sicher geht.

    Je Anfrage: ``status`` (``ok``, ``replaced``, ``no_price``, ``currency_mismatch``,
    ``unknown``), ``symbol`` und ``alternatives``. Ersetzt wird nur über die ISIN: Dasselbe
    Kürzel kann an einer anderen Börse ein anderes Unternehmen sein.
    """
    queries = [_normalized(q) for q in queries]
    deadline = time.monotonic() + RESOLVE_BUDGET_S
    checks = []
    for query in queries:
        late = time.monotonic() > deadline
        checks.append(("unknown", None) if late else await check_symbol(db, query.ticker, query.currency))

    broken = [q for q, (status, _) in zip(queries, checks) if status in ("no_price", "currency_mismatch")]
    isins = [isin for isin in map(_clean_isin, broken) if isin]
    listings = await _figi_listings(isins) if isins else {}

    results = []
    for query, (status, listed_in) in zip(queries, checks):
        result = {"status": status, "symbol": query.ticker, "currency": listed_in, "alternatives": []}
        if status in ("no_price", "currency_mismatch"):
            found = await _alternatives(db, query, listings, deadline, limit=MAX_ALTERNATIVES)
            if found is None:
                result |= {"status": "unknown", "currency": None}
            elif found and found[0]["same_security"] and query.currency:
                result |= {"status": "replaced", "symbol": found[0]["symbol"], "currency": found[0]["currency"]}
            else:
                result["alternatives"] = found
        results.append(result)
    return results


@asynccontextmanager
async def user_slot(db: AsyncSession, user_id: uuid.UUID) -> AsyncIterator[None]:
    """Höchstens eine Symbolsuche je Nutzer. Alle Abrufe gehen durch den gemeinsamen
    Yahoo-Lock; parallele Suchen eines Nutzers bremsten sonst die Kurse aller anderen."""
    key = f"symbol_resolve:{user_id}"
    # Weder Warten noch Suchen soll eine Connection aus dem Pool belegen.
    await release_db_connection(db)
    deadline = time.monotonic() + _SLOT_WAIT_S
    while not cache.acquire_lock(key, _SLOT_TTL_S):
        if time.monotonic() > deadline:
            raise HTTPException(429, "Es läuft schon eine Suche nach Handelsplätzen. Versuche es gleich noch einmal.")
        await asyncio.sleep(0.5)
    try:
        yield
    finally:
        cache.release_lock(key)


# --- Bestehende Positionen ---


def _symbol_changed_key(position_id: uuid.UUID) -> str:
    return f"symbol_changed:{position_id}"


def note_symbol_changed(position_id: uuid.UUID) -> None:
    """Gibt einem neuen Symbol Zeit für den ersten Kurs, bevor es als kurslos gilt."""
    cache.set(_symbol_changed_key(position_id), True, ttl=int(_NEW_POSITION_GRACE.total_seconds()))


def _listing_currency_key(symbol: str) -> str:
    return f"listing_currency:{symbol}"


def _held_yahoo_symbol(pos: Position) -> str | None:
    """Yahoo-Symbol einer gehaltenen Position, die ihren Kurs von dort bezieht."""
    if pos.type not in RESOLVABLE_TYPES or pos.gold_org or has_manual_price(pos) or float(pos.shares or 0) <= 0:
        return None
    return pos.yfinance_ticker or pos.ticker or None


async def warm_listing_currencies(db: AsyncSession) -> int:
    """Merkt sich die Notierungswährung aller gehaltenen Titel. Läuft täglich im Worker.

    So kostet ``list_symbol_issues`` keinen Yahoo-Abruf je Seitenaufruf.
    """
    positions = (await db.execute(select(Position).where(Position.is_active.is_(True)))).scalars().all()
    symbols = sorted({s for s in map(_held_yahoo_symbol, positions) if s and is_market_ticker(s)})
    # Die Schleife dauert Minuten; so lange soll keine Verbindung aus dem Pool warten.
    await db.rollback()
    warmed = 0
    for symbol in symbols:
        if cache.get(f"quote_currency:{symbol}") is None:
            await asyncio.sleep(_WARM_PAUSE_S)
        currency = await _listing_currency(symbol)
        if currency:
            cache.set(_listing_currency_key(symbol), currency, ttl=_LISTING_CURRENCY_TTL_S)
            warmed += 1
    return warmed


async def list_symbol_issues(db: AsyncSession, user_id: uuid.UUID, now: datetime | None = None) -> list[dict]:
    """Gehaltene Positionen des Nutzers, deren Symbol keinen brauchbaren Kurs liefert.

    ``no_price``: kein Kurs, der höchstens 5 Tage hinter dem frischesten Kurs aller Titel
    liegt. Bei einem Gesamtausfall des Feeds ist auch der alt, dann meldet die Liste
    nichts. ``currency_mismatch``: Yahoo notiert in einer anderen Währung als die Position.
    """
    now = now or utcnow()
    rows = await db.execute(
        select(Position).where(Position.user_id == user_id, Position.is_active.is_(True)).order_by(Position.ticker)
    )
    held = [(pos, symbol) for pos in rows.scalars().all() if (symbol := _held_yahoo_symbol(pos))]
    if not held:
        return []
    symbols = sorted({symbol for _, symbol in held})
    latest: dict[str, date] = dict((await db.execute(
        select(PriceCache.ticker, func.max(PriceCache.date))
        .where(PriceCache.ticker.in_(symbols)).group_by(PriceCache.ticker)
    )).tuples().all())
    reference = await db.scalar(select(func.max(PriceCache.date)).where(PriceCache.source == "yahoo"))
    if reference is None:
        return []
    cutoff = reference - timedelta(days=_STALE_AFTER_DAYS)
    currencies = cache.get_many([_listing_currency_key(symbol) for symbol in symbols])

    issues = []
    for pos, symbol in held:
        listed_in = currencies.get(_listing_currency_key(symbol))
        if symbol not in latest or latest[symbol] < cutoff:
            if pos.created_at and now - pos.created_at < _NEW_POSITION_GRACE:
                continue
            if cache.get(_symbol_changed_key(pos.id)):
                continue
            reason = "no_price"
        elif listed_in and listed_in != _clean_currency(pos.currency):
            reason = "currency_mismatch"
        else:
            continue
        issues.append({
            "position_id": str(pos.id),
            "ticker": pos.ticker,
            "name": pos.name,
            "symbol": symbol,
            "isin": pos.isin,
            "currency": pos.currency,
            "reason": reason,
            "listing_currency": listed_in if reason == "currency_mismatch" else None,
        })
    return issues
