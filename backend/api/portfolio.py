import asyncio
import logging
import uuid
from typing import Optional

from fastapi import APIRouter, Depends, HTTPException, Query, Request
from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession

from api.auth import limiter
from auth import get_current_user
from constants.limits import RL_READ
from db import get_db
from models.position import AssetType, Position
from models.price_alert import PriceAlert
from models.user import User
from services.correlation_service import compute_correlation_matrix, result_cache_ttl
from services.bucket_correlation_service import compute_bucket_correlation_matrix
from services.earnings_service import (
    get_upcoming_earnings_for_portfolio,
    upcoming_earnings_cache_ttl,
)
from services.portfolio_service import (
    SUMMARY_CACHE_TTL,
    bump_portfolio_cache_version,
    get_portfolio_summary_cached,
    portfolio_cache_version,
)
from services.encryption_helpers import decrypt_field, decrypt_and_mask_iban
from api.schemas import PortfolioSummaryResponse

logger = logging.getLogger(__name__)

router = APIRouter(prefix="/api/portfolio", tags=["portfolio"])

from services import cache as app_cache
_SUMMARY_TTL = SUMMARY_CACHE_TTL


def invalidate_portfolio_cache(user_id: str) -> None:
    """Invalidate the cached portfolio data for a user. Call after any write that changes portfolio data.

    Löscht die Summary und wechselt die Versionsmarke: abgeleitete Caches
    (Historie, Monatsrenditen, Total-Return, Korrelation, Earnings-Vorschau)
    tragen sie im Schlüssel und werden danach nicht mehr gelesen (K039).
    """
    app_cache.delete(f"portfolio_summary:{user_id}")
    bump_portfolio_cache_version(user_id)


async def _enrich_summary(db: AsyncSession, user: User, summary: dict) -> dict:
    """Per-Request-Anreicherung der rohen Portfolio-Summary.

    Cache-Vertrag (Review 2026-07-02, M4+M16): der Key
    ``portfolio_summary:{user_id}`` enthaelt NUR die unangereicherte Summary —
    keine entschluesselten PII (bank_name/iban/notes) im Redis (at-rest via
    RDB/AOF!) und keine volatilen Felder (active_alerts, change_pct_24h).
    Beide Writer (dieser Endpoint + /api/alerts in main.py) schreiben dieselbe
    rohe Form; die Anreicherung laeuft NACH dem Cache-Read pro Request.

    Arbeitet auf einer Kopie (Positions-Dicts werden kopiert), damit das
    gecachte Objekt roh bleibt — der Memory-Layer des Caches liefert dieselbe
    Referenz zurueck.
    """
    positions = [dict(p) for p in summary.get("positions", [])]
    enriched = {**summary, "positions": positions}
    if not positions:
        return enriched

    pos_ids = [p["id"] for p in positions]
    result = await db.execute(
        select(Position.id, Position.bank_name, Position.iban, Position.notes,
               Position.coingecko_id, Position.yfinance_ticker, Position.ticker,
               Position.type)
        .where(Position.id.in_(pos_ids), Position.user_id == user.id)
    )
    extra = {str(r.id): r for r in result}
    alert_result = await db.execute(
        select(PriceAlert.ticker, func.count())
        .where(PriceAlert.user_id == user.id, PriceAlert.is_active == True)
        .group_by(PriceAlert.ticker)
    )
    alerts_by_ticker = {row[0]: row[1] for row in alert_result.all()}

    # 24h change from cached price data. Alle Schlüssel in EINEM Roundtrip und
    # in einem Thread: je Position ein synchrones Redis-GET blockierte den
    # Event-Loop bei jedem Summary-Request (K064).
    def _price_key(e) -> str:
        # Die coingecko_id zählt nur beim Typ crypto. Bei jedem anderen Typ ist
        # sie ein Altbestand; die Position läuft dann über ihren Yahoo-Ticker.
        if e.type == AssetType.crypto and e.coingecko_id:
            return f"crypto:{e.coingecko_id}"
        return f"price:{e.yfinance_ticker or e.ticker}"

    price_keys = {p["id"]: _price_key(extra[p["id"]]) for p in positions if p["id"] in extra}
    cached_prices = (
        await asyncio.to_thread(app_cache.get_many, list(dict.fromkeys(price_keys.values())))
        if price_keys else {}
    )

    for p in positions:
        e = extra.get(p["id"])
        if not e:
            continue
        p["bank_name"] = decrypt_field(e.bank_name)
        p["iban"] = decrypt_and_mask_iban(e.iban)
        p["notes"] = decrypt_field(e.notes)
        p["active_alerts"] = alerts_by_ticker.get(p["ticker"], 0)
        price_data = cached_prices.get(price_keys[p["id"]])
        p["change_pct_24h"] = price_data.get("change_pct") if price_data else None
    return enriched


@router.get("/summary", response_model=PortfolioSummaryResponse)
@limiter.limit("60/minute")
async def portfolio_summary(request: Request, db: AsyncSession = Depends(get_db), user: User = Depends(get_current_user)):
    # Der Cache hält NUR die rohe Summary — Anreicherung (PII, Alerts,
    # 24h-Change) passiert unten pro Request (Review 2026-07-02, M4+M16).
    summary = await get_portfolio_summary_cached(db, user.id)
    return await _enrich_summary(db, user, summary)


@router.get("/symbol-issues")
@limiter.limit(RL_READ)
async def symbol_issues(request: Request, db: AsyncSession = Depends(get_db), user: User = Depends(get_current_user)):
    """Positionen, deren Symbol keinen Kurs oder einen in fremder Währung liefert."""
    from services.symbol_resolver_service import list_symbol_issues
    return {"issues": await list_symbol_issues(db, user.id)}


@router.get("/correlation-matrix")
@limiter.limit("60/minute")
async def correlation_matrix(
    request: Request,
    period: str = Query("90d", pattern="^(30d|90d|180d|1y)$"),
    include_cash: bool = Query(False),
    include_pension: bool = Query(False),
    include_commodity: bool = Query(True),
    include_crypto: bool = Query(True),
    bucket_id: Optional[uuid.UUID] = Query(None),
    user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
) -> dict:
    """Paarweise Korrelations-Matrix + HHI-Konzentration fuer das Liquid-Portfolio.

    bucket_id (optional): filtert auf Positionen des Buckets.

    Cache-Key wird mit dem externen v1-Endpoint geteilt, damit Cron-Briefe und
    User-Logins sich den gleichen Service-Cache teilen.
    """
    bucket_suffix = f":b{bucket_id}" if bucket_id else ""
    cache_key = (
        f"external:correlation:{user.id}:v{portfolio_cache_version(user.id)}:{period}"
        f":c{int(include_cash)}p{int(include_pension)}"
        f"m{int(include_commodity)}k{int(include_crypto)}:v2{bucket_suffix}"
    )
    cached = app_cache.get(cache_key)
    if cached is not None:
        return cached
    try:
        data = await compute_correlation_matrix(
            db,
            user.id,
            period=period,
            include_cash=include_cash,
            include_pension=include_pension,
            include_commodity=include_commodity,
            include_crypto=include_crypto,
            bucket_id=bucket_id,
        )
    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e))
    except Exception:
        logger.exception("correlation-matrix failed")
        raise HTTPException(status_code=503, detail="correlation_matrix_unavailable")
    # 24h, gleicher Key wie External; degenerierte Resultate (Yahoo-Ausfall)
    # nur 60s — sonst pinnt ein transienter Fehler die Matrix einen Tag.
    app_cache.set(cache_key, data, ttl=result_cache_ttl(data))
    return data


@router.get("/buckets/correlation-matrix")
@limiter.limit("60/minute")
async def buckets_correlation_matrix(
    request: Request,
    period: str = Query("90d", pattern="^(30d|90d|180d|1y|all)$"),
    user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
) -> dict:
    """Paarweise Korrelations-Matrix zwischen den User-Buckets.

    Basiert auf bucket_snapshots, TWR-bereinigt. PE/RE/Vorsorge ausgeschlossen.
    """
    cache_key = f"buckets:correlation:{user.id}:v{portfolio_cache_version(user.id)}:{period}:v1"
    cached = app_cache.get(cache_key)
    if cached is not None:
        return cached
    try:
        data = await compute_bucket_correlation_matrix(db, user.id, period=period)
    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e))
    except Exception:
        logger.exception("bucket correlation matrix failed")
        raise HTTPException(status_code=503, detail="bucket_correlation_unavailable")
    app_cache.set(cache_key, data, ttl=3600)
    return data


@router.get("/upcoming-earnings")
@limiter.limit("60/minute")
async def upcoming_earnings(
    request: Request,
    days: int = Query(7, ge=1, le=60),
    include_etfs: bool = Query(True),
    user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
) -> dict:
    """Liefert naechste Earnings-Termine fuer die Portfolio-Positionen."""
    cache_key = (
        f"external:upcoming_earnings:{user.id}:v{portfolio_cache_version(user.id)}"
        f":{days}:{int(include_etfs)}:v1"
    )
    cached = app_cache.get(cache_key)
    if cached is not None:
        return cached
    try:
        data = await get_upcoming_earnings_for_portfolio(
            db,
            user.id,
            days=days,
            include_etfs=include_etfs,
        )
    except Exception:
        logger.exception("upcoming-earnings failed")
        raise HTTPException(status_code=503, detail="upcoming_earnings_unavailable")
    # 12 h; mit earnings_fetch_failed-Warnung nur 5 Minuten, sonst bliebe ein
    # unvollständiges Resultat einen halben Tag stehen (K013).
    app_cache.set(cache_key, data, ttl=upcoming_earnings_cache_ttl(data))
    return data
