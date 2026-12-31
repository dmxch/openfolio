import asyncio
import datetime
import logging
import uuid

from fastapi import APIRouter, Depends, HTTPException, Query, Request
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from api.auth import limiter
from api.portfolio import invalidate_portfolio_cache
from auth import get_current_user
from constants.benchmarks import ALLOWED_BENCHMARKS
from constants.limits import RL_READ
from db import get_db
from models.position import Position
from models.user import User
from services.history_service import get_portfolio_history
from services.recalculate_service import recalculate_position, recalculate_all_positions
from api.schemas import RecalculateRequest

logger = logging.getLogger(__name__)

router = APIRouter(prefix="/api/portfolio", tags=["performance"])


@router.get("/history")
@limiter.limit("30/minute")
async def portfolio_history(
    request: Request,
    db: AsyncSession = Depends(get_db),
    user: User = Depends(get_current_user),
    start: datetime.date = Query(default=None),
    end: datetime.date = Query(default=None),
    benchmark: str = Query(default="^GSPC", pattern=r"^[\^A-Z0-9.\-=]{1,20}$"),
    bucket_id: uuid.UUID | None = Query(default=None),
    liquid: bool = Query(default=False),
    raw: bool = Query(default=False),
):
    """Indexierte Tageskurve (cash-flow-bereinigt) Portfolio vs Benchmark.

    bucket_id (optional): skopiert die Kurve auf die Positionen eines Buckets —
    selbe portfolio_indexed-Methodik wie das Gesamtportfolio. Speist Equity-Curve,
    Rolling-Returns und Underwater-Drawdown auf der Performance-Seite.

    liquid=true schliesst Cash/Vorsorge aus (nur Rendite-Risikobuch) — fuer
    Konsistenz mit den Risiko-Kennzahlen (die ebenfalls liquid rechnen).

    raw=true liefert jeden Tag statt des 5-Tage-Rasters. Extremwerte wie der
    Tiefpunkt eines Drawdowns stimmen nur auf der vollen Reihe.

    Limit 30/min (statt frueher 5/min): die Performance-Seite faechert dieses
    Endpoint ueber Equity-Curve + Drawdown-Chart und pro aufgeklapptem Bucket auf;
    der 15-min-Cache faengt die wiederholten Reads ab (analog /drawdown).
    """
    # Das Frontend sendet nur Werte der Allowlist (feste Auswahl oder der
    # Benchmark eines Buckets, der beim Speichern geprüft wird). Jeder andere
    # Ticker wäre ein eigener Cache-Schlüssel mit vollem Kurs-Download (K024).
    if benchmark not in ALLOWED_BENCHMARKS:
        raise HTTPException(status_code=400, detail="Ungültiger Benchmark-Ticker")
    if not start:
        start = datetime.date.today() - datetime.timedelta(days=365)
    if not end:
        end = datetime.date.today()
    return await get_portfolio_history(
        db, start, end, benchmark, user_id=user.id, bucket_id=bucket_id, liquid=liquid,
        downsample=not raw,
    )


@router.get("/monthly-returns")
@limiter.limit("5/minute")
async def portfolio_monthly_returns(request: Request, db: AsyncSession = Depends(get_db), user: User = Depends(get_current_user)):
    from services.performance_history_service import get_monthly_returns
    return await get_monthly_returns(db, user_id=user.id)


@router.get("/benchmark-returns")
@limiter.limit("60/minute")
async def benchmark_returns(request: Request, ticker: str = "^GSPC", user: User = Depends(get_current_user)):
    """Monthly returns for a benchmark index (default: S&P 500)."""
    if ticker not in ALLOWED_BENCHMARKS:
        raise HTTPException(status_code=400, detail="Ungültiger Benchmark-Ticker")
    from services.benchmark_service import get_benchmark_monthly_returns
    return await asyncio.to_thread(get_benchmark_monthly_returns, ticker)


@router.get("/total-return")
# Das Ergebnis ist 60 s gecacht; die Performance-Seite ruft die Route je Aufbau
# zweimal auf, mit 5/minute lief der dritte Seitenaufruf in ein 429 (K061).
@limiter.limit(RL_READ)
async def total_return(request: Request, db: AsyncSession = Depends(get_db), user: User = Depends(get_current_user)):
    from services.total_return_service import get_total_return
    return await get_total_return(db, user_id=user.id)


@router.get("/risk-metrics")
@limiter.limit("10/minute")
async def risk_metrics(
    request: Request,
    db: AsyncSession = Depends(get_db),
    user: User = Depends(get_current_user),
    start: datetime.date = Query(default=None),
    end: datetime.date = Query(default=None),
    benchmark: str | None = Query(default=None, pattern=r"^[\^A-Z0-9.\-=]{1,20}$"),
    bucket_id: uuid.UUID | None = Query(default=None),
):
    """Risiko-Kennzahlen (Sharpe/Sortino/Calmar/Vol/Information-Ratio + Rolling).

    Additive Read-Kennzahlen aus der cash-flow-bereinigten Index-Reihe; beruehrt
    keine geschuetzte Performance-Berechnung. bucket_id (optional) skopiert auf
    einen Bucket. Ohne explizites `benchmark` wird pro Bucket der konfigurierte
    `bucket.benchmark` verwendet (sonst ^GSPC). Bei zu wenig Historie: 422.
    """
    if benchmark is not None and benchmark not in ALLOWED_BENCHMARKS:
        raise HTTPException(status_code=400, detail="Ungültiger Benchmark-Ticker")
    if not end:
        end = datetime.date.today()
    if not start:
        start = end - datetime.timedelta(days=365 * 5)
    from services.risk_metrics_service import compute_risk_metrics
    result = await compute_risk_metrics(
        db, start, end, benchmark=benchmark, user_id=user.id, bucket_id=bucket_id
    )
    if result.get("error") == "insufficient_history":
        raise HTTPException(
            status_code=422,
            detail=(
                f"Zu wenig Historie fuer Risiko-Kennzahlen "
                f"(min. {21} Handelstage, vorhanden: {result.get('n_obs', 0)})."
            ),
        )
    return result


@router.get("/drawdown")
@limiter.limit("30/minute")
async def portfolio_drawdown(
    request: Request,
    period: str = Query(default="ytd", pattern="^(ytd|1m|3m|6m|1y|all)$"),
    db: AsyncSession = Depends(get_db),
    user: User = Depends(get_current_user),
):
    """Peak-to-Trough Max-Drawdown ueber die Periode + Drawdown-Bremse-Flag."""
    from services.drawdown_service import get_max_drawdown
    return await get_max_drawdown(db, user.id, period=period)


@router.get("/realized-gains")
@limiter.limit("5/minute")
async def realized_gains(
    request: Request,
    bucket_id: uuid.UUID | None = Query(None),
    db: AsyncSession = Depends(get_db),
    user: User = Depends(get_current_user),
):
    from services.total_return_service import get_realized_gains
    return await get_realized_gains(db, user_id=user.id, bucket_id=bucket_id)


@router.get("/fee-summary")
@limiter.limit("60/minute")
async def fee_summary(request: Request, db: AsyncSession = Depends(get_db), user: User = Depends(get_current_user)):
    from services.total_return_service import get_fee_summary
    return await get_fee_summary(db, user_id=user.id)


@router.get("/daily-change")
@limiter.limit("5/minute")
async def portfolio_daily_change(request: Request, db: AsyncSession = Depends(get_db), user: User = Depends(get_current_user)):
    """Calculate today's portfolio change using price_cache (not positions.current_price)."""
    from services.performance_service import calculate_daily_change
    return await calculate_daily_change(db, user.id)


@router.get("/allocation/core-satellite")
@limiter.limit("60/minute")
async def core_satellite_allocation(
    request: Request,
    db: AsyncSession = Depends(get_db),
    user: User = Depends(get_current_user),
    view: str = Query(default="liquid"),
):
    """Return core/satellite/unassigned allocation breakdown."""
    from services.allocation_service import get_core_satellite_allocation
    return await get_core_satellite_allocation(db, user.id, view)


@router.post("/recalculate")
@limiter.limit("5/minute")
async def recalculate_portfolio(
    request: Request,
    data: RecalculateRequest | None = None,
    db: AsyncSession = Depends(get_db),
    user: User = Depends(get_current_user),
):
    """Recalculate cost_basis_chf for all or selected positions from transactions."""
    if data and data.tickers:
        pos_result = await db.execute(
            select(Position).where(
                Position.ticker.in_(data.tickers),
                Position.user_id == user.id,
                Position.is_active == True,
            )
        )
        positions_to_recalc = pos_result.scalars().all()
        results = []
        for pos in positions_to_recalc:
            r = await recalculate_position(db, pos.id)
            results.append(r)
        await db.commit()
    else:
        results = await recalculate_all_positions(db, user_id=user.id)
    # Beide Zweige haben committet. Der Snapshot-Regen unten wechselt nur die
    # Versionsmarke; die Summary trägt sie nicht im Schlüssel.
    invalidate_portfolio_cache(str(user.id))

    positions = [
        {
            "ticker": r["ticker"],
            "old_cost_basis_chf": r["old_cost_basis_chf"],
            "new_cost_basis_chf": r["new_cost_basis_chf"],
            "delta_chf": round(r["new_cost_basis_chf"] - r["old_cost_basis_chf"], 2),
        }
        for r in results
        if "error" not in r
    ]

    # Snapshots (Portfolio + Bucket) im Hintergrund aus dem Ledger neu bauen.
    # "Neu berechnen" aktualisiert lt. UI auch die Performance; bisher blieben die
    # Snapshots aber stale (nur Cost-Basis wurde gerechnet), sodass rueckdatierte
    # Trades Bucket-TWR/Drawdown verfaelschten. from_date=2000-01-01 erzwingt den
    # vollen Regen (regenerate_snapshots klemmt intern auf die erste Transaktion).
    from datetime import date as _date
    from services.snapshot_trigger import trigger_snapshot_regen
    trigger_snapshot_regen(user.id, _date(2000, 1, 1))

    return {
        "recalculated": len(positions),
        "positions": positions,
        "snapshots_regenerating": True,
    }


@router.post("/fix-total-chf")
@limiter.limit("5/minute")
async def fix_total_chf(request: Request, db: AsyncSession = Depends(get_db), user: User = Depends(get_current_user)):
    """Recalculate total_chf from fx_rate_to_chf for all foreign currency transactions."""
    from services.transaction_service import fix_foreign_total_chf
    return await fix_foreign_total_chf(db, user.id)


@router.post("/regenerate-snapshots")
@limiter.limit("5/minute")
async def regenerate_snapshots_endpoint(
    request: Request,
    db: AsyncSession = Depends(get_db),
    user: User = Depends(get_current_user),
):
    """Regenerate all portfolio snapshots from transaction history + historical prices.

    Läuft über denselben Schutz wie der Hintergrund-Regen: 409, solange für
    den Nutzer schon ein Lauf läuft (K080).
    """
    from services.snapshot_trigger import run_snapshot_regen
    result = await run_snapshot_regen(user.id)
    if result is None:
        raise HTTPException(
            status_code=409,
            detail="Die Snapshots werden bereits neu berechnet. Bitte später erneut versuchen.",
        )
    return result


@router.post("/earnings/refresh")
@limiter.limit("5/minute")
async def refresh_earnings(request: Request, db: AsyncSession = Depends(get_db), user: User = Depends(get_current_user)):
    """Fetch and store next earnings dates for all active stock/etf positions."""
    from services.earnings_service import refresh_all_earnings
    return await refresh_all_earnings(db, user.id)
