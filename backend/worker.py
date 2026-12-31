"""Background worker for scheduled jobs (separated from API process).

Runs APScheduler with:
- Intraday price refresh (every 60s during market hours, 15min otherwise)
- Daily full refresh (7:00 AM Zurich) with macro, earnings, snapshots
- Token cleanup (3:00 AM Zurich)
- Startup warmup + initial refresh
"""

import asyncio
import functools
import logging
import math
import signal
import sys
from contextlib import asynccontextmanager
from contextvars import ContextVar
from datetime import time, datetime
from zoneinfo import ZoneInfo

import yf_patch  # noqa: F401 — must be first to patch yfinance

from logging_config import setup_logging
setup_logging("worker")
logger = logging.getLogger("worker")

from apscheduler.schedulers.asyncio import AsyncIOScheduler
from apscheduler.triggers.cron import CronTrigger
from apscheduler.triggers.interval import IntervalTrigger
from apscheduler.events import (
    EVENT_JOB_ERROR,
    EVENT_JOB_EXECUTED,
    EVENT_JOB_MISSED,
    EVENT_JOB_SUBMITTED,
)
from sqlalchemy import text

from datetime import timedelta
from dateutils import utcnow, utcnow_aware
from db import async_session, engine
from services.cache_service import YAHOO_BUDGET_WORKER_S, refresh_cache, _save_refresh_state_to_db
from services.worker_health_service import (
    compute_stale,
    get_all_health,
    max_age_for_interval,
    record_job_run,
)


import pathlib

SCHEDULER_ADVISORY_LOCK_ID = 123456789
EPS_SCANNER_ADVISORY_LOCK_ID = 123456790
TZ_ZURICH = ZoneInfo("Europe/Zurich")

# Strong-reference set: prevents the Python GC from collecting pending asyncio
# Tasks before they finish. Each task removes itself via add_done_callback.
# Gleiches Muster wie ntfy_service._pending.
_pending_tasks: set[asyncio.Task] = set()


def _spawn_task(coro) -> asyncio.Task:
    """Create a fire-and-forget task with a strong reference (GC-Schutz)."""
    task = asyncio.create_task(coro)
    _pending_tasks.add(task)
    task.add_done_callback(_pending_tasks.discard)
    return task


# --- Abgefangene Fehler an die Job-Health melden ------------------------------
# Fast jeder Job faengt seine Fehler ab, damit Folgeschritte laufen und der
# Scheduler weiterlaeuft. APScheduler sieht den Lauf deshalb als Erfolg, und
# worker_job_health zeigte «success», waehrend der Job jede Minute scheiterte.
# Die Jobs merken den Fehler hier vor; der Listener schreibt daraus «error».
_job_failures: ContextVar[list[str] | None] = ContextVar("worker_job_failures", default=None)
# job_id -> Fehlertext des gerade beendeten Laufs, gelesen von _on_job_executed.
_reported_failures: dict[str, str] = {}


def _note_job_failure(step: str, exc: BaseException | str | None = None) -> None:
    """Merkt einen abgefangenen Fehler des laufenden Jobs fuer die Job-Health vor.

    Ohne ``exc`` gilt die Exception, die gerade behandelt wird. Ausserhalb eines
    Scheduler-Laufs (Start-Refresh, Tests) passiert nichts.
    """
    failures = _job_failures.get()
    if failures is None:
        return
    if exc is None:
        exc = sys.exc_info()[1]
    detail = f"{type(exc).__name__}: {exc}" if isinstance(exc, BaseException) else str(exc or "failed")
    failures.append(f"{step}: {detail}"[:300])


def _health_tracked(func, job_id: str):
    """Wrappt eine Job-Funktion: vorgemerkte Fehler landen unter ``job_id``."""
    @functools.wraps(func)
    async def _run(*args, **kwargs):
        failures: list[str] = []
        token = _job_failures.set(failures)
        try:
            return await func(*args, **kwargs)
        finally:
            _job_failures.reset(token)
            if failures:
                _reported_failures[job_id] = "; ".join(failures)
    return _run


def _track_job_health(scheduler) -> None:
    """Haengt _health_tracked an jeden registrierten Job."""
    for job in scheduler.get_jobs():
        job.modify(func=_health_tracked(job.func, job.id))


def _refresh_problem(result: dict | None) -> str | None:
    """Fehlertext, wenn refresh_cache keinen vollstaendigen Lauf meldet, sonst None."""
    if not isinstance(result, dict):
        return None
    status = result.get("status")
    if status in ("error", "timeout"):
        return f"status={status} {result.get('error') or ''}".strip()
    if result.get("yahoo_error"):
        return f"yahoo={result['yahoo_error']}"
    return None


@asynccontextmanager
async def advisory_lock(lock_id: int):
    """PG-Advisory-Lock auf einer DEDIZIERTEN, für die gesamte Job-Dauer
    gehaltenen Connection.

    pg_advisory_lock ist connection-gebunden. Vorher liefen Lock und Unlock
    über eine Session, deren Connection durch Commits zwischendurch in den
    Pool zurückging — das Unlock landete auf einer ANDEREN Connection, das
    Lock leakte im Pool und Folge-Refreshes skippten bis zu 1h silent
    (Review 2026-06-10, H5). Yields: bool (Lock erhalten).
    """
    conn = await engine.connect()
    try:
        res = await conn.execute(
            text("SELECT pg_try_advisory_lock(:lid)"), {"lid": lock_id}
        )
        acquired = bool(res.scalar())
        # Session-Level-Lock überlebt das Commit; Commit beendet nur die
        # implizite Transaktion (sonst idle-in-transaction für Job-Dauer).
        await conn.commit()
        try:
            yield acquired
        finally:
            if acquired:
                try:
                    await conn.execute(
                        text("SELECT pg_advisory_unlock(:lid)"), {"lid": lock_id}
                    )
                    await conn.commit()
                except Exception:
                    # Unlock fehlgeschlagen → Connection NICHT in den Pool
                    # zurückgeben (Advisory-Locks überleben rollback/reset).
                    logger.warning("Advisory unlock failed — invalidating connection", exc_info=True)
                    await conn.invalidate()
    finally:
        await conn.close()
HEARTBEAT_FILE = pathlib.Path("/app/data/worker_heartbeat")
HEARTBEAT_FILE.parent.mkdir(parents=True, exist_ok=True)
HEARTBEAT_FILE.touch(exist_ok=True)


def is_market_hours() -> bool:
    """Check if US markets are open (15:30-22:00 CET, weekdays)."""
    now = datetime.now(TZ_ZURICH)
    if now.weekday() >= 5:
        return False
    return time(15, 30) <= now.time() <= time(22, 0)


def is_extended_hours() -> bool:
    """Check if pre/post-market or European markets are active (8:00-23:00 CET, weekdays)."""
    now = datetime.now(TZ_ZURICH)
    if now.weekday() >= 5:
        return False
    return time(8, 0) <= now.time() <= time(23, 0)


async def price_refresh():
    """Lightweight price-only refresh (no macro, no snapshots). Skips outside extended hours."""
    # Write heartbeat for Docker health check (every 60s, even when skipping refresh)
    HEARTBEAT_FILE.touch(exist_ok=True)
    if not is_extended_hours():
        return
    async with advisory_lock(SCHEDULER_ADVISORY_LOCK_ID) as acquired:
        if not acquired:
            # Skip MUSS geloggt werden — ein leakendes Lock war vorher nur
            # als "Kurse still stale" sichtbar (Review 2026-06-10, H5).
            logger.info("Price refresh skipped — another instance holds the advisory lock")
            return
        async with async_session() as db:
            try:
                result = await asyncio.wait_for(
                    refresh_cache(db, silent=True, yahoo_budget=YAHOO_BUDGET_WORKER_S), timeout=120
                )
                tickers = result.get("tickers_refreshed", 0)
                if tickers > 0:
                    logger.info(f"Price refresh: {tickers} tickers updated")
                problem = _refresh_problem(result)
                if problem:
                    _note_job_failure("refresh_cache", problem)
            except asyncio.TimeoutError:
                logger.error("Price refresh timed out")
                _note_job_failure("refresh_cache", "timeout after 120s")
                from services.cache_service import _load_refresh_state_from_db
                prev = await _load_refresh_state_from_db()
                await _save_refresh_state_to_db({
                    "refreshing": False, "started_at": None, "ticker_count": 0,
                    "status": "timeout", "last_refresh": prev.get("last_refresh"),
                    "errors": ["Refresh abgebrochen nach 120s"],
                })

    # Check price alerts after every refresh
    await _check_alerts()


async def daily_refresh():
    """Full daily refresh: prices + macro + earnings + snapshots."""
    async with advisory_lock(SCHEDULER_ADVISORY_LOCK_ID) as acquired:
        if not acquired:
            logger.info("Daily refresh skipped — another instance holds the advisory lock")
            return

        async with async_session() as db:
            try:
                result = await asyncio.wait_for(
                    refresh_cache(db, yahoo_budget=YAHOO_BUDGET_WORKER_S), timeout=120
                )
                logger.info(f"Daily refresh: {result.get('tickers_refreshed', 0)} tickers")
                problem = _refresh_problem(result)
                if problem:
                    _note_job_failure("refresh_cache", problem)
            except asyncio.TimeoutError:
                logger.error("Daily refresh timed out after 120s")
                _note_job_failure("refresh_cache", "timeout after 120s")
                from services.cache_service import _load_refresh_state_from_db
                prev = await _load_refresh_state_from_db()
                await _save_refresh_state_to_db({
                    "refreshing": False, "started_at": None, "ticker_count": 0,
                    "status": "timeout", "last_refresh": prev.get("last_refresh"),
                    "errors": ["Refresh abgebrochen nach 120s"],
                })
                # KEIN return: die Post-Tasks (v.a. _record_snapshot) MUESSEN auch bei
                # Timeout laufen — sonst entsteht eine permanente, unsichtbare Luecke in
                # der Snapshot-/Performance-Historie. Ein Snapshot auf den zuletzt
                # gecachten Kursen ist besser als gar keiner (analog price_refresh).

    # Post-refresh tasks
    await _refresh_macro_indicators()
    await _refresh_earnings_dates()
    await _check_alerts()
    await _record_snapshot()


async def _refresh_macro_indicators():
    try:
        from services.macro_indicators_service import persist_indicators_async
        async with async_session() as db:
            await persist_indicators_async(db)
            logger.info("Macro indicators refreshed")
    except Exception as e:
        logger.warning(f"Macro indicators refresh failed: {e}")
        _note_job_failure("macro_indicators")


async def _refresh_earnings_dates():
    try:
        from services.earnings_service import get_next_earnings_date
        from sqlalchemy import select
        from models.position import Position
        from yf_patch import yf_to_thread

        async with async_session() as db:
            result = await db.execute(
                select(Position).where(
                    Position.is_active == True,
                    Position.shares > 0,
                    Position.type.in_(["stock", "etf"]),
                )
            )
            positions = result.scalars().all()

            # Parallel earnings fetch — Semaphore ≤ 3 ist Pflicht: yfinance
            # .calendar-Bursts > 3 parallel führen zu stundenlangem IP-Ban
            # (dokumentierter Erfahrungswert, Review 2026-06-10, M12).
            sem = asyncio.Semaphore(3)
            async def _fetch_one(pos):
                async with sem:
                    yf_ticker = pos.yfinance_ticker or pos.ticker
                    # yf_to_thread: der Abruf wartet am Ticker-Lock und soll dabei
                    # keinen Thread des Default-Executors belegen.
                    return pos, await yf_to_thread(get_next_earnings_date, yf_ticker)

            results = await asyncio.gather(*[_fetch_one(p) for p in positions], return_exceptions=True)
            count = 0
            for r in results:
                if isinstance(r, Exception):
                    continue
                pos, ed = r
                if ed:
                    pos.next_earnings_date = ed
                    count += 1
            await db.commit()
            logger.info(f"Earnings refresh: {count}/{len(positions)} dates updated")
    except Exception as e:
        logger.warning(f"Earnings refresh failed: {e}")
        _note_job_failure("earnings_dates")


async def _check_alerts():
    try:
        from services.price_alert_service import (
            check_price_alerts,
            send_alert_emails,
            send_alert_pushes,
        )
        async with async_session() as db:
            triggered = await check_price_alerts(db)
            if triggered:
                logger.info(f"Price alerts triggered: {len(triggered)}")
            # Email-Pfad IMMER aufrufen (auch ohne neue Trigger): liefert
            # frueher getriggerte, aber noch unversandte Alerts nach
            # (Delivery-Tracking via PriceAlert.notification_sent, H5 —
            # der 15-Min-Throttle verzoegert nur noch statt zu verwerfen).
            await send_alert_emails(triggered)
            if triggered:
                # ntfy push: fire-and-forget after email path. Failures
                # within send_alert_pushes are logged but never raise.
                await send_alert_pushes(triggered)
    except Exception as e:
        logger.warning(f"Price alert check failed: {e}")
        _note_job_failure("price_alerts")


async def _record_snapshot():
    try:
        from services.snapshot_service import record_daily_snapshot
        async with async_session() as db:
            count = await record_daily_snapshot(db)
            logger.info(f"Portfolio snapshots recorded: {count}")
    except Exception as e:
        logger.warning(f"Snapshot recording failed: {e}")
        _note_job_failure("snapshot")


async def _check_breakout_alerts():
    """Check watchlist tickers for Donchian breakouts and send email alerts."""
    try:
        from services.breakout_alert_service import check_breakout_alerts
        async with async_session() as db:
            await check_breakout_alerts(db)
    except Exception as e:
        logger.warning(f"Breakout alert check failed: {e}")
        _note_job_failure("breakout_alerts")


async def _check_etf_200dma_alerts():
    """Check broad index ETFs for below-200-DMA condition and send email alerts."""
    try:
        from services.etf_200dma_alert_service import check_etf_200dma_alerts
        async with async_session() as db:
            await check_etf_200dma_alerts(db)
    except Exception as e:
        logger.warning(f"ETF 200-DMA alert check failed: {e}")
        _note_job_failure("etf_200dma_alerts")


async def _check_rule_alerts():
    """Run generate_alerts per user and email a digest of rule-based alerts."""
    try:
        from services.rule_alert_service import check_rule_alerts
        async with async_session() as db:
            await check_rule_alerts(db)
    except Exception as e:
        logger.warning(f"Rule-Alert check failed: {e}")
        _note_job_failure("rule_alerts")


async def _bucket_consistency_check():
    """Daily Sanity-Check: sum(bucket_snapshots) ~ portfolio_snapshots.

    Toleranz max(±1 CHF, ±0.05%). Loggt Warnungen — kein User-facing Alert.
    """
    try:
        from services.bucket_consistency_service import check_all_users
        async with async_session() as db:
            summary = await check_all_users(db, days=7)
            if summary["users_with_issues"] > 0:
                logger.warning(
                    "Bucket consistency: %d/%d users with mismatches (samples=%s)",
                    summary["users_with_issues"],
                    summary["total_checked"],
                    summary["samples"],
                )
            else:
                logger.info(
                    "Bucket consistency OK: %d users checked, 0 mismatches",
                    summary["total_checked"],
                )
    except Exception:
        logger.exception("Bucket consistency check failed")
        _note_job_failure("bucket_consistency")


async def _check_bucket_drawdown_brakes():
    """Daily: pro Bucket pruefen ob bucket.risk_rules.drawdown_brake_pct erreicht.

    Idempotenz via bucket_alert_log — max 1 Alert pro (user, bucket, type, date).
    bucket_age_days >= 7 Gate.
    """
    try:
        from services.bucket_drawdown_service import check_bucket_drawdown_brakes
        async with async_session() as db:
            result = await check_bucket_drawdown_brakes(db)
            logger.info(
                "Bucket drawdown brake check: checked=%s triggered=%s skipped_young=%s skipped_idempotent=%s",
                result.get("checked"),
                result.get("triggered"),
                result.get("skipped_young"),
                result.get("skipped_idempotent"),
            )
    except Exception:
        logger.exception("Bucket drawdown brake check failed")
        _note_job_failure("bucket_drawdown_brake")


async def _check_bucket_total_drift():
    """Daily: pro Bucket pruefen ob bucket.risk_rules.max_total_pct ueberschritten.

    Cross-Bucket-Constraint: Anteil am liquiden Gesamtportfolio.
    Idempotenz via bucket_alert_log — max 1 Alert pro (user, bucket, type, date).
    """
    try:
        from services.bucket_drift_service import check_bucket_total_drift
        async with async_session() as db:
            result = await check_bucket_total_drift(db)
            logger.info(
                "Bucket drift check: checked=%s triggered=%s skipped_idempotent=%s emails_sent=%s",
                result.get("checked"),
                result.get("triggered"),
                result.get("skipped_idempotent"),
                result.get("emails_sent"),
            )
    except Exception:
        logger.exception("Bucket drift check failed")
        _note_job_failure("bucket_total_drift")


async def _check_pending_dividends():
    """Daily 09:30 CET: detect dividend Ex-Dates from yfinance and persist
    pending_dividends rows. After daily_refresh (07:00) and 13F (08:00),
    so FX rates are fresh for ``expected_gross_chf``-Berechnung.
    """
    try:
        from services.pending_dividend_service import run_dividend_detection
        async with async_session() as db:
            result = await run_dividend_detection(db)
            logger.info(
                "Dividend detection: created=%s matched=%s skipped=%s "
                "skipped_split=%s errors=%s",
                result.get("created"),
                result.get("matched"),
                result.get("skipped"),
                result.get("skipped_split"),
                result.get("errors"),
            )
    except Exception:
        logger.exception("Dividend detection failed")
        _note_job_failure("dividend_detection")

    # Im selben Lauf (FX frisch, Detection-Caches warm): Dividenden-Forecast
    # pro User neu berechnen + cachen. Gedrosselt, eigener try-Block, damit ein
    # Forecast-Fehler die Detection nicht verdeckt (und umgekehrt).
    try:
        from services.dividend_forecast_service import refresh_dividend_forecasts
        async with async_session() as db:
            fc = await refresh_dividend_forecasts(db)
            logger.info("Dividend forecast refresh: users=%s ok=%s", fc.get("users"), fc.get("ok"))
    except Exception:
        logger.exception("Dividend forecast refresh failed")
        _note_job_failure("dividend_forecast")


async def _send_pending_dividends_digest():
    """Sunday 09:00 CET: weekly email digest of all open pending dividends
    per user. Respects AlertPreference category=pending_dividend with
    notify_email=True (default off).
    """
    try:
        from services.pending_dividend_service import _send_weekly_pending_dividends_digest
        await _send_weekly_pending_dividends_digest()
    except Exception:
        logger.exception("Pending-dividends weekly digest failed")
        _note_job_failure("dividend_weekly_digest")


async def cleanup_expired_tokens():
    from datetime import timedelta
    from dateutils import utcnow
    from sqlalchemy import delete as sa_delete
    from models.user import RefreshToken
    from models.password_reset_token import PasswordResetToken

    async with async_session() as db:
        now = utcnow()
        cutoff = now - timedelta(days=7)

        result = await db.execute(
            sa_delete(RefreshToken).where(
                (RefreshToken.revoked == True) | (RefreshToken.expires_at < now),
                RefreshToken.created_at < cutoff,
            )
        )
        rt_deleted = result.rowcount

        result = await db.execute(
            sa_delete(PasswordResetToken).where(
                (PasswordResetToken.used == True) | (PasswordResetToken.expires_at < now)
            )
        )
        prt_deleted = result.rowcount

        await db.commit()
        logger.info(f"Token cleanup: {rt_deleted} refresh tokens, {prt_deleted} reset tokens removed")


async def cot_weekly_refresh():
    """Pull CFTC Commitments of Traders snapshots (isolated macro panel).

    Saturday 09:00 Europe/Zurich — CFTC publishes on Fridays, Saturday is safe.
    See SCOPE_SMART_MONEY_V4.md Block 1.
    """
    try:
        from services.macro.cot_service import refresh_cot_snapshots
        result = await refresh_cot_snapshots()
        logger.info(
            "COT weekly refresh: inserted=%s rows_parsed=%s status=%s errors=%s",
            result.get("inserted"),
            result.get("rows_parsed"),
            result.get("status"),
            len(result.get("errors", [])),
        )
        # Der Refresh faengt seine Fehler selbst ab und meldet sie im Status
        # (ok, partial, no_data). Ohne diese Zeile blieb die Job-Health gruen.
        if result.get("status") != "ok":
            _note_job_failure(
                "cot_refresh",
                "; ".join(str(e) for e in result.get("errors", []))[:200] or str(result.get("status")),
            )
    except Exception as exc:
        # AC-4: never crash the worker — keep last known snapshot intact
        logger.warning(f"COT weekly refresh failed: {exc}")
        _note_job_failure("cot_refresh")


async def refresh_13f_holdings_job():
    """Daily check for new 13F-HR filings from tracked superinvestor funds."""
    try:
        from services.screening.sec_13f_service import refresh_13f_holdings
        async with async_session() as db:
            result = await refresh_13f_holdings(db)
            logger.info("13F refresh: %s", result)
    except Exception:
        logger.exception("13F refresh failed")
        _note_job_failure("sec_13f_refresh")


async def refresh_form4_job():
    """Quant-Probe (Kill-Gate 2026-08-15): SEC Form 4 Insider-Trades fuer
    Portfolio + Watchlist Universum. Bei <3 Trade-Kippungen am 2026-08-15
    wird der Job + Service + Migration zurueckgerollt.
    """
    try:
        from services.screening.sec_form4_service import refresh_form4_universe
        async with async_session() as db:
            result = await refresh_form4_universe(db)
            logger.info("form4 refresh: %s", result)
    except Exception:
        logger.exception("form4 refresh failed")
        _note_job_failure("sec_form4_refresh")


async def refresh_estimate_revisions_job():
    """Quant-Probe (Kill-Gate 2026-08-15): Tagessnapshot FMP-Konsens-Estimates
    fuer Portfolio + Watchlist Universum. Service berechnet 30/60/90d-Deltas
    on-demand aus der Snapshot-Historie.
    """
    try:
        from services.quant.estimate_revisions_service import refresh_estimate_revisions
        async with async_session() as db:
            result = await refresh_estimate_revisions(db)
            logger.info("estimate_revisions refresh: %s", result)
    except Exception:
        logger.exception("estimate_revisions refresh failed")
        _note_job_failure("estimate_revisions_refresh")


async def refresh_eps_quarterly_job():
    """EPS-Scanner: taeglich 04:00 CET Quartals-Reported-EPS fuer das
    S&P-500-Universum fetchen (Finnhub primaer, yfinance-Fallback).

    Eigene Advisory-Lock-ID (entkoppelt vom Price-/Daily-Refresh-Lock), damit
    der lange Finnhub-Batch keinen anderen Job blockiert. Status + Heartbeat
    landen in AppSetting[eps_scanner_last_run] (feedback_scheduled_jobs_need_liveness).
    """
    async with advisory_lock(EPS_SCANNER_ADVISORY_LOCK_ID) as acquired:
        if not acquired:
            logger.info("EPS-Scanner refresh skipped — another instance holds the lock")
            return
        try:
            from services.eps_scanner_service import refresh_eps_quarterly
            async with async_session() as db:
                result = await refresh_eps_quarterly(db)
                logger.info("EPS-Scanner refresh: %s", result)
        except Exception:
            logger.exception("EPS-Scanner refresh failed")
            _note_job_failure("eps_scanner_refresh")


async def industries_refresh_job():
    """Daily snapshot of TradingView US-industries (branchen-rotation)."""
    try:
        from services.tradingview_industries_service import refresh_industries
        async with async_session() as db:
            result = await refresh_industries(db)
            logger.info("industries refresh: %s", result)
    except Exception:
        # Never wipe existing snapshot on transient scrape errors.
        logger.exception("industries refresh failed")
        _note_job_failure("industries_refresh")


async def etf_holdings_refresh_job():
    """Wöchentlich Mo 04:30 CET: refresh User-ETF-Holdings via FMP für
    Konzentrations-Banner (Phase B + Phase 1.1). Idempotent durch TTL-Check
    pro ETF. Per-ETF-Failures werden geloggt, andere ETFs laufen weiter.

    Phase 1.1: Nach dem Refresh wird ein Post-Refresh-Coverage-Check
    ausgeführt. Wenn FMP einen neuen Ticker reinrotiert (recent IPO,
    M&A-Resultat), der nicht in `ticker_industries`/`SECTOR_OVERRIDES`
    klassifiziert ist → Coverage degradiert silent. Der Check schreibt
    eine Warning mit Liste der unclassified Tickers ins Log, damit der
    Operator das in den nächsten SECTOR_OVERRIDES-Sweep aufnehmen kann.
    """
    try:
        from services.etf_holdings_service import refresh_all_user_etfs
        async with async_session() as db:
            result = await refresh_all_user_etfs(db)
            logger.info("etf_holdings_refresh: %s", result)
            # Fehler je ETF faengt der Refresh selbst ab. Ein dauerhaft
            # scheiternder Anbieter erreicht die Job-Health nur ueber diese Zeile.
            if result.get("errors"):
                _note_job_failure("etf_holdings_refresh", f"{len(result['errors'])} ETF failed")
    except Exception:
        logger.exception("etf_holdings_refresh failed")
        _note_job_failure("etf_holdings_refresh")
        return

    # Post-Refresh-Coverage-Check (Phase 1.1)
    try:
        await _check_sector_coverage_after_refresh()
    except Exception:
        logger.exception("post-refresh sector-coverage check failed")
        _note_job_failure("sector_coverage_check")


async def _check_sector_coverage_after_refresh():
    """Nach etf_holdings-Refresh: prüfe Sektor-Coverage pro ETF.
    Schreibt Warning wenn unclassified Tickers existieren — gegen Silent-Decay.

    Bond-ETFs sind ausgenommen: ihre Holdings sind strukturell sektorlos, die
    Warnung wäre dauerhaft und durch keinen SECTOR_OVERRIDES-Eintrag behebbar.
    """
    from sqlalchemy import select, distinct
    from models.etf_holding import EtfHolding
    from services.etf_holdings_service import get_bond_etf_tickers
    from services.sector_classification_service import classify_tickers_bulk
    from services.analysis_config import SECTOR_COVERAGE_MIN_PCT

    async with async_session() as db:
        bond_etfs = await get_bond_etf_tickers(db)

        # Distinct holdings pro ETF
        stmt = select(EtfHolding.etf_ticker, EtfHolding.holding_ticker, EtfHolding.weight_pct)
        if bond_etfs:
            stmt = stmt.where(EtfHolding.etf_ticker.not_in(sorted(bond_etfs)))
        rows = (await db.execute(stmt)).all()
        if not rows:
            return

        # Bulk-Klassifikation aller distinct holding_tickers.
        # classify_tickers_bulk öffnet ohne db_conn eine eigene SYNC-Connection
        # und blockiert — im Worker-Event-Loop nur via to_thread (sonst hängen
        # Heartbeat und alle anderen Jobs an der DB-Latenz).
        all_tickers = list({r[1] for r in rows})
        sectors = await asyncio.to_thread(classify_tickers_bulk, all_tickers)

        # Coverage pro ETF berechnen
        per_etf: dict[str, dict] = {}
        for etf_t, hold_t, weight in rows:
            entry = per_etf.setdefault(etf_t, {"classified": 0.0, "unclassified": 0.0, "unclass_tickers": []})
            w = float(weight)
            # NaN passiert den SQL-Read unbemerkt (Postgres ordnet NaN als groesstes
            # Element) und wuerde classified/unclassified NaN machen, wodurch die
            # Coverage-Warnung fuer den ETF still unterdrueckt wird -> hier ausfiltern.
            if not math.isfinite(w):
                continue
            if sectors.get(hold_t) is None:
                entry["unclassified"] += w
                entry["unclass_tickers"].append((hold_t, w))
            else:
                entry["classified"] += w

        for etf_t, data in per_etf.items():
            total = data["classified"] + data["unclassified"]
            if total <= 0:
                continue
            classified_pct = data["classified"] / total * 100.0
            if classified_pct < SECTOR_COVERAGE_MIN_PCT:
                # Warning mit den größten unclassified Tickers
                top_unclass = sorted(data["unclass_tickers"], key=lambda x: -x[1])[:10]
                top_str = ", ".join(f"{t}({w:.2f}%)" for t, w in top_unclass)
                logger.warning(
                    "sector-coverage degraded: %s at %.1f%% (threshold %.0f%%). "
                    "Add to SECTOR_OVERRIDES: %s",
                    etf_t, classified_pct, SECTOR_COVERAGE_MIN_PCT, top_str,
                )


async def sector_rotation_stale_check_job():
    """Weekly check: flag ticker_industries rows whose industry_name no longer
    exists in the latest TradingView industries snapshot. Emails the operator
    when mismatches are present so silent decay doesn't accumulate over months.
    """
    try:
        from services.screening.sector_rotation_stale_check import run_stale_check_with_alert
        async with async_session() as db:
            report = await run_stale_check_with_alert(db)
            logger.info("sector-rotation stale-check: %s", report)
    except Exception:
        logger.exception("sector-rotation stale-check failed")
        _note_job_failure("sector_rotation_stale_check")


async def price_staleness_check_job():
    """Daily check: flag active positions whose cached price has gone stale
    (silent yfinance feed death, e.g. a renamed/delisted symbol). Emails the
    operator so a frozen price doesn't quietly drive performance/MRS/score.
    """
    try:
        from services.price_staleness_service import run_staleness_check_with_alert
        async with async_session() as db:
            report = await run_staleness_check_with_alert(db)
            logger.info("price-staleness check: %s", report)
    except Exception:
        logger.exception("price-staleness check failed")
        _note_job_failure("price_staleness_check")
    try:
        from services.symbol_resolver_service import warm_listing_currencies
        async with async_session() as db:
            logger.info("listing currencies known for %d symbols", await warm_listing_currencies(db))
    except Exception:
        logger.exception("listing currency refresh failed")
        _note_job_failure("price_staleness_check")


# Tagesscan: Abstand der Versuche, die globale Scan-Sperre zu nehmen.
SCAN_LOCK_RETRY_INTERVAL_S = 300


async def _wait_for_scan_lock() -> bool:
    """Nimmt die globale Scan-Sperre fuer den Tagesscan (K021).

    Die Sperre kennt keinen Besitzer. Stirbt der Prozess eines ueber die API
    gestarteten Scans (Deploy), bleibt sie bis zu SCAN_LOCK_TTL_S stehen. Die
    Versuche reichen deshalb ueber diese TTL hinaus: eine haengende Sperre
    verzoegert den Tagesscan dann nur. False heisst: sie war durchgehend belegt.
    """
    from services.screening.screening_service import SCAN_LOCK_TTL_S, try_acquire_scan_lock

    retries = SCAN_LOCK_TTL_S // SCAN_LOCK_RETRY_INTERVAL_S + 1
    for attempt in range(retries + 1):
        if try_acquire_scan_lock():
            return True
        if attempt < retries:
            logger.warning(
                "Daily screening scan: scan lock busy, retry %d of %d in %d s",
                attempt + 1, retries, SCAN_LOCK_RETRY_INTERVAL_S,
            )
            await asyncio.sleep(SCAN_LOCK_RETRY_INTERVAL_S)
    return False


async def daily_screening_scan():
    """Run the full composite screening scan once per day at 09:30 CET.

    Laeuft nach den Source-Refreshes (13F 08:00, Form 4 08:30, Estimates 09:00),
    damit alle Pipeline-Inputs frisch sind. Bisher musste der Scan manuell
    via POST /api/screening/scan getriggert werden.

    Der Job nimmt die Scan-Sperre selbst. Bleibt sie belegt, faellt der Scan
    nicht still aus: der Job meldet den Fehler an die Job-Health.
    """
    from services.screening.screening_service import release_scan_lock, run_scan
    from models.screening import ScreeningScan

    if not await _wait_for_scan_lock():
        logger.error("Daily screening scan not started: scan lock stayed busy")
        _note_job_failure("daily_screening_scan", "scan lock busy")
        return

    async with async_session() as db:
        try:
            scan = ScreeningScan(status="pending", steps=[])
            db.add(scan)
            await db.commit()
            await db.refresh(scan)
            scan_id = scan.id
        except BaseException:
            # Ab run_scan gibt der Scan die Sperre frei, bis dorthin dieser Job.
            release_scan_lock()
            raise
        try:
            await run_scan(db, scan_id, lock_held=True)
            logger.info("Daily screening scan %s completed", scan_id)
        except Exception:
            logger.exception("Daily screening scan %s failed", scan_id)
            _note_job_failure("daily_screening_scan")
            # Session kann nach DB-Fehler in failed transaction state sein —
            # ohne rollback wirft db.get() PendingRollbackError und der Scan
            # bliebe ewig auf "running" (Review 2026-06-10, M8).
            await db.rollback()
            scan = await db.get(ScreeningScan, scan_id)
            if scan:
                scan.status = "error"
                scan.error = "Daily scan failed"
                await db.commit()


async def cleanup_old_screening_scans():
    """Delete screening scans older than 365 days. Cascades to ScreeningResult."""
    from datetime import timedelta
    from dateutils import utcnow
    from sqlalchemy import delete as sa_delete
    from models.screening import ScreeningScan

    async with async_session() as db:
        now = utcnow()
        cutoff = now - timedelta(days=365)

        result = await db.execute(
            sa_delete(ScreeningScan).where(ScreeningScan.started_at < cutoff)
        )
        deleted = result.rowcount
        await db.commit()

        if deleted > 0:
            logger.info(f"Screening cleanup: {deleted} scans older than 365 days removed")


async def cleanup_stale_import_uploads():
    """Delete raw import CSVs older than 30 min across ALL user upload directories."""
    try:
        from services.import_service import cleanup_stale_uploads
        deleted = await asyncio.to_thread(cleanup_stale_uploads)
        if deleted > 0:
            logger.info(f"Import upload cleanup: {deleted} stale files removed")
    except Exception as e:
        logger.warning(f"Import upload cleanup failed: {e}")
        _note_job_failure("import_upload_cleanup")


async def warmup_market_cache():
    """Pre-load sector rotation and market climate into cache."""
    from services.sector_analyzer import get_sector_rotation
    from services.market_analyzer import get_market_climate

    try:
        await asyncio.to_thread(get_sector_rotation)
        logger.info("Cache warmup: sector rotation loaded")
    except Exception as e:
        logger.warning(f"Cache warmup: sector rotation failed: {e}")

    try:
        await asyncio.to_thread(get_market_climate)
        logger.info("Cache warmup: market climate loaded")
    except Exception as e:
        logger.warning(f"Cache warmup: market climate failed: {e}")


async def startup_refresh():
    """Initial refresh after a short delay."""
    await asyncio.sleep(3)
    await warmup_market_cache()

    try:
        from services.cache_service import seed_historical_prices
        async with async_session() as db:
            await seed_historical_prices(db)
    except Exception as e:
        logger.warning(f"Historical seed failed: {e}")

    await daily_refresh()


async def per_signal_backtest_job():
    """Monatlich: Per-Signal-Forward-Return-Decomposition über die akkumulierten
    ScreeningResult-Snapshots berechnen und persistieren (Multi-Regime-Historie
    für Invariante #3). Gedrosselt über fetch_price_histories (Semaphore 3,
    Batch 50, Retry/Backoff) — yfinance-Burst-sicher. Eigener try-Block."""
    MIN_SAMPLES = 100
    try:
        from services.screening.backtest_harness import (
            DEFAULT_WEIGHTS, aggregate_per_signal, collect_per_signal_samples,
        )
        from services.signal_backtest_service import persist_run

        weights = dict(DEFAULT_WEIGHTS)
        data = await collect_per_signal_samples(weights)
        logger.info(
            "per_signal_backtest: snapshots=%s samples=%s",
            data.get("n_snapshots"), data.get("n_samples"),
        )
        if data["n_samples"] < MIN_SAMPLES:
            logger.warning(
                "per_signal_backtest: insufficient samples (%s < %s) — skip persist",
                data["n_samples"], MIN_SAMPLES,
            )
            return
        rows = aggregate_per_signal(data["samples"], list(weights.keys()), weights)
        async with async_session() as db:
            n = await persist_run(
                db,
                run_date=data["as_of"],
                rows=rows,
                n_samples=data["n_samples"],
                earliest_scan=data["earliest_scan"],
                latest_scan=data["latest_scan"],
            )
        logger.info(
            "per_signal_backtest persisted run_date=%s rows=%d samples=%d regime=%s..%s",
            data["as_of"], n, data["n_samples"], data["earliest_scan"], data["latest_scan"],
        )
    except Exception:
        logger.exception("per_signal_backtest job failed")
        _note_job_failure("per_signal_backtest")


# --- Job-Liveness/Health (APScheduler-Listener -> worker_job_health) ---------
# Der Worker laeuft als eigener Prozess; ein STILL nicht mehr feuernder Job
# bliebe sonst unbemerkt. Ein Listener stempelt nach jedem Lauf eine Heartbeat-
# Zeile; ein stuendlicher Meta-Check ERROR-loggt stale/failing Jobs (Alert-Hook).
_WORKER_STARTED_AT = None
_scheduler_ref = None
_job_submit_times: dict[str, "datetime"] = {}


# So viele kuenftige Laeufe prueft _expected_interval_seconds hoechstens, und so
# weit schaut es voraus. 64 Laeufe decken bei einem Tages-Job gut zwei Monate,
# 400 Tage decken jeden Monats-Job ueber ein ganzes Jahr.
_INTERVAL_SAMPLE_FIRES = 64
_INTERVAL_HORIZON = timedelta(days=400)


def _expected_interval_seconds(trigger) -> float | None:
    """Laengster Abstand zwischen zwei Laeufen laut Trigger (kein Hardcoding).

    Ein Cron-Trigger feuert nicht immer im gleichen Abstand: ein Monats-Job alle
    28 bis 31 Tage, ein Werktags-Job mit einer Luecke ueber das Wochenende. Die
    Frist des Meta-Checks muss den laengsten Abstand decken. Der Abstand der
    naechsten zwei Laeufe allein reicht nicht: Im Januar gemessen sind das 28
    Tage (1.2. bis 1.3.), der Job selbst ist aber erst nach 31 Tagen wieder
    faellig und galt darum zwei Tage lang faelschlich als ueberfaellig.
    """
    fixed = getattr(trigger, "interval", None)
    if isinstance(fixed, timedelta):
        return fixed.total_seconds()
    try:
        prev = trigger.get_next_fire_time(None, utcnow_aware())
        if prev is None:
            return None
        horizon = prev + _INTERVAL_HORIZON
        longest: float | None = None
        for _ in range(_INTERVAL_SAMPLE_FIRES):
            nxt = trigger.get_next_fire_time(prev, prev + timedelta(seconds=1))
            if nxt is None:
                break
            gap = (nxt - prev).total_seconds()
            if longest is None or gap > longest:
                longest = gap
            if nxt > horizon:
                break
            prev = nxt
        return longest
    except Exception:
        return None


def _max_age_for_job(job_id: str) -> int | None:
    if _scheduler_ref is None:
        return None
    try:
        job = _scheduler_ref.get_job(job_id)
    except Exception:
        return None
    if job is None or job.trigger is None:
        return None
    interval = _expected_interval_seconds(job.trigger)
    return max_age_for_interval(interval) if interval is not None else None


def _record_health_async(job_id, status, runtime_ms, error, max_age_s) -> None:
    async def _go():
        try:
            async with async_session() as db:
                await record_job_run(
                    db, job_id, status,
                    runtime_ms=runtime_ms, error=error, max_age_s=max_age_s,
                )
        except Exception:
            logger.exception("worker_health record failed job_id=%s", job_id)
    try:
        _spawn_task(_go())
    except RuntimeError:
        pass  # kein laufender Loop (Shutdown) — Heartbeat ist best-effort


def _on_job_submitted(event) -> None:
    _job_submit_times[event.job_id] = utcnow()


def _runtime_ms_for(job_id) -> int | None:
    start = _job_submit_times.pop(job_id, None)
    if start is None:
        return None
    return int((utcnow() - start).total_seconds() * 1000)


def _on_job_executed(event) -> None:
    # Ein Lauf ohne Exception ist nur dann ein Erfolg, wenn der Job keinen
    # abgefangenen Fehler vorgemerkt hat (siehe _note_job_failure).
    reported = _reported_failures.pop(event.job_id, None)
    _record_health_async(
        event.job_id, "error" if reported else "success", _runtime_ms_for(event.job_id), reported,
        _max_age_for_job(event.job_id),
    )


def _on_job_error(event) -> None:
    _reported_failures.pop(event.job_id, None)
    err = repr(event.exception) if getattr(event, "exception", None) else "unknown"
    _record_health_async(
        event.job_id, "error", _runtime_ms_for(event.job_id), err,
        _max_age_for_job(event.job_id),
    )


def _on_job_missed(event) -> None:
    _record_health_async(event.job_id, "missed", None, None, _max_age_for_job(event.job_id))


async def _check_job_liveness():
    """Stuendlich: stale/failing Jobs finden und ERROR-loggen (Alert-Hook fuers
    Monitoring; kein System-ntfy vorhanden). Logs/uptime-kuma picken das auf."""
    try:
        async with async_session() as db:
            rows = await get_all_health(db)
        known = None
        if _scheduler_ref is not None:
            try:
                known = [j.id for j in _scheduler_ref.get_jobs()]
            except Exception:
                known = None
        unhealthy = compute_stale(
            rows, utcnow(),
            worker_started_at=_WORKER_STARTED_AT, known_job_ids=known,
            known_job_max_age={jid: _max_age_for_job(jid) for jid in known} if known else None,
        )
        if not unhealthy:
            logger.info("worker_job_liveness: alle %d Jobs gesund", len(rows))
            return
        for s in unhealthy:
            logger.error(
                "worker_job_unhealthy job_id=%s reason=%s age_s=%s max_age_s=%s consecutive_failures=%s",
                s["job_id"], s["reason"], s["age_s"], s["max_age_s"], s["consecutive_failures"],
            )
    except Exception:
        logger.exception("worker_job_liveness check failed")
        _note_job_failure("job_liveness_check")


# APScheduler verwirft einen Lauf schon nach 1 Sekunde Verspaetung. Blockiert
# ein Job den Event-Loop kurz ueber den Startzeitpunkt eines anderen, entfiel
# dessen Lauf. Nach einem Neustart holt der Scheduler trotzdem nichts nach:
# der Job-Store liegt im Speicher, die naechste Laufzeit zaehlt ab dem Start.
JOB_MISFIRE_GRACE_S = 300


def _build_scheduler() -> AsyncIOScheduler:
    return AsyncIOScheduler(job_defaults={"misfire_grace_time": JOB_MISFIRE_GRACE_S})


async def main():
    # DB health check
    async with engine.begin() as conn:
        await conn.execute(text("SELECT 1"))
    logger.info("Database connected")

    # Start scheduler
    scheduler = _build_scheduler()

    # Daily full refresh at 7:00 AM Zurich (macro, earnings, snapshots)
    scheduler.add_job(
        daily_refresh,
        CronTrigger(hour=7, minute=0, timezone="Europe/Zurich"),
        id="daily_refresh",
    )

    # Intraday price refresh during extended hours (every 60s)
    scheduler.add_job(
        price_refresh,
        IntervalTrigger(seconds=60),
        id="intraday_refresh",
        max_instances=1,
    )

    # Token cleanup at 3:00 AM
    scheduler.add_job(
        cleanup_expired_tokens,
        CronTrigger(hour=3, minute=0, timezone="Europe/Zurich"),
        id="token_cleanup",
    )

    # Screening scan cleanup at 04:00 CET (after token cleanup at 03:00)
    scheduler.add_job(
        cleanup_old_screening_scans,
        CronTrigger(hour=4, minute=0, timezone="Europe/Zurich"),
        id="screening_cleanup",
    )

    # Stale import upload cleanup hourly (raw CSVs >30 min, across all users)
    scheduler.add_job(
        cleanup_stale_import_uploads,
        IntervalTrigger(hours=1),
        id="import_upload_cleanup",
        max_instances=1,
    )

    # CFTC COT weekly refresh — Saturday 09:00 Europe/Zurich (published Fridays)
    scheduler.add_job(
        cot_weekly_refresh,
        CronTrigger(hour=9, minute=0, day_of_week="sat", timezone="Europe/Zurich"),
        id="cot_weekly_refresh",
    )

    # SEC 13F daily check at 08:00 CET (new filings from tracked funds)
    scheduler.add_job(
        refresh_13f_holdings_job,
        CronTrigger(hour=8, minute=0, timezone="Europe/Zurich"),
        id="sec_13f_refresh",
    )

    # SEC Form 4 daily refresh at 08:30 CET (Quant-Probe, Kill-Gate 2026-08-15)
    # Laeuft nach 13F-Job damit ticker_cik_map nicht doppelt geladen wird.
    scheduler.add_job(
        refresh_form4_job,
        CronTrigger(hour=8, minute=30, timezone="Europe/Zurich"),
        id="sec_form4_refresh",
    )

    # FMP Estimate-Revisions Snapshot 09:00 CET (Quant-Probe, Kill-Gate 2026-08-15)
    scheduler.add_job(
        refresh_estimate_revisions_job,
        CronTrigger(hour=9, minute=0, timezone="Europe/Zurich"),
        id="estimate_revisions_refresh",
    )

    # Composite-Screening-Scan 09:30 CET — nach 13F (08:00), Form 4 (08:30),
    # Estimates (09:00), damit alle Pipeline-Inputs frisch sind.
    scheduler.add_job(
        daily_screening_scan,
        CronTrigger(hour=9, minute=30, timezone="Europe/Zurich"),
        id="daily_screening_scan",
    )

    # EPS-Scanner refresh — taeglich 04:00 CET (nach US-Boersenende, vor
    # daily_refresh @ 07:00). Eigener Advisory-Lock. Laufzeit ~50-60 min fuer das
    # S&P-1500-Universe (~1503 Ticker @ 30 Finnhub-Calls/min) + yfinance-Fallback;
    # kein hartes Per-Job-Timeout (APScheduler), faengt aber vor 07:00 fertig.
    scheduler.add_job(
        refresh_eps_quarterly_job,
        CronTrigger(hour=4, minute=0, timezone="Europe/Zurich"),
        id="eps_scanner_refresh",
        max_instances=1,
        misfire_grace_time=3600,  # bei Worker-Downtime um 04:00 Lauf nachholen
    )

    # TradingView US-industries daily snapshot at 01:30 CET (after US close)
    scheduler.add_job(
        industries_refresh_job,
        CronTrigger(hour=1, minute=30, timezone="Europe/Zurich"),
        id="industries_refresh",
    )

    # ETF-Holdings refresh — wöchentlich Mo 04:30 CET (Phase B Core-Overlap).
    # Idempotent durch TTL-Check (30 Tage) — wenn ein ETF schon frisch ist,
    # wird er übersprungen. Robuster als monatlicher Cron gegen Failures.
    scheduler.add_job(
        etf_holdings_refresh_job,
        CronTrigger(hour=4, minute=30, day_of_week="mon", timezone="Europe/Zurich"),
        id="etf_holdings_refresh",
    )

    # Weekly stale-check on ticker→industry mapping at Monday 06:30 CET
    # (industries_refresh runs daily at 01:30, so on Monday at 06:30 the
    # latest snapshot is fresh and any drift is real, not just lag).
    scheduler.add_job(
        sector_rotation_stale_check_job,
        CronTrigger(hour=6, minute=30, day_of_week="mon", timezone="Europe/Zurich"),
        id="sector_rotation_stale_check",
    )

    # Breakout alerts at 22:30 CET (after US market close)
    scheduler.add_job(
        _check_breakout_alerts,
        CronTrigger(hour=22, minute=30, timezone="Europe/Zurich"),
        id="breakout_alerts",
    )

    # ETF 200-DMA alerts at 22:35 CET (after US market close)
    scheduler.add_job(
        _check_etf_200dma_alerts,
        CronTrigger(hour=22, minute=35, timezone="Europe/Zurich"),
        id="etf_200dma_alerts",
    )

    # Portfolio-rule alert digest at 22:40 CET (after breakout + ETF-200DMA jobs)
    scheduler.add_job(
        _check_rule_alerts,
        CronTrigger(hour=22, minute=40, timezone="Europe/Zurich"),
        id="rule_alerts",
    )

    # Bucket consistency check at 03:30 CET (after token cleanup, before screening cleanup)
    scheduler.add_job(
        _bucket_consistency_check,
        CronTrigger(hour=3, minute=30, timezone="Europe/Zurich"),
        id="bucket_consistency",
    )

    # Bucket drawdown brake check at 07:30 CET (after daily_refresh @ 07:00 which records snapshots)
    scheduler.add_job(
        _check_bucket_drawdown_brakes,
        CronTrigger(hour=7, minute=30, timezone="Europe/Zurich"),
        id="bucket_drawdown_brake",
    )

    # Bucket drift check at 07:35 CET (nach drawdown-brake, gleicher Datenstand).
    scheduler.add_job(
        _check_bucket_total_drift,
        CronTrigger(hour=7, minute=35, timezone="Europe/Zurich"),
        id="bucket_total_drift",
    )

    # Price-staleness check at 07:40 CET — nach daily_refresh (07:00) der den
    # Cache fuellt, damit veraltete Feeds gegen frische Peers erkannt werden.
    scheduler.add_job(
        price_staleness_check_job,
        CronTrigger(hour=7, minute=40, timezone="Europe/Zurich"),
        id="price_staleness_check",
    )

    # Dividenden-Tracker daily detection at 09:30 CET — nach daily_refresh
    # (07:00) und SEC 13F (08:00), damit FX-Rates frisch sind.
    scheduler.add_job(
        _check_pending_dividends,
        CronTrigger(hour=9, minute=30, timezone="Europe/Zurich"),
        id="dividend_detection",
    )

    # Wöchentlicher Pending-Dividenden-Email-Digest Sonntag 09:00 CET (R6).
    scheduler.add_job(
        _send_pending_dividends_digest,
        CronTrigger(day_of_week="sun", hour=9, minute=0, timezone="Europe/Zurich"),
        id="dividend_weekly_digest",
    )

    # Per-Signal-Backtest monatlich am 1. um 02:00 CET (US-Markt zu, vor
    # industries_refresh-Cluster). Akkumuliert die Multi-Regime-Historie je
    # Einzelsignal. Läuft lange (~Universe-Fetch); großzügige misfire-grace.
    scheduler.add_job(
        per_signal_backtest_job,
        CronTrigger(day=1, hour=2, minute=0, timezone="Europe/Zurich"),
        id="per_signal_backtest",
        max_instances=1,
        misfire_grace_time=7200,
    )

    # Job-Liveness/Staleness-Meta-Check stuendlich — ERROR-loggt Jobs, die STILL
    # nicht mehr feuern oder wiederholt fehlschlagen (Silent-Stale-Detektor).
    scheduler.add_job(
        _check_job_liveness,
        IntervalTrigger(hours=1),
        id="job_liveness_check",
        max_instances=1,
    )

    # Abgefangene Fehler der Jobs an die Job-Health melden (alle Jobs oben).
    _track_job_health(scheduler)

    # Heartbeat-Globals + Listener registrieren, BEVOR Jobs feuern.
    global _WORKER_STARTED_AT, _scheduler_ref
    _WORKER_STARTED_AT = utcnow()
    _scheduler_ref = scheduler
    scheduler.add_listener(_on_job_submitted, EVENT_JOB_SUBMITTED)
    scheduler.add_listener(_on_job_executed, EVENT_JOB_EXECUTED)
    scheduler.add_listener(_on_job_error, EVENT_JOB_ERROR)
    scheduler.add_listener(_on_job_missed, EVENT_JOB_MISSED)

    scheduler.start()
    logger.info("Scheduler started (daily 07:00 + intraday every 60s + breakout alerts 22:30 + ETF 200-DMA 22:35 + rule alerts 22:40)")

    # Run initial refresh (starke Task-Referenz gegen GC, siehe _spawn_task)
    _spawn_task(startup_refresh())

    # Keep running until signal
    stop_event = asyncio.Event()

    def handle_signal():
        logger.info("Shutdown signal received")
        stop_event.set()

    loop = asyncio.get_event_loop()
    for sig in (signal.SIGTERM, signal.SIGINT):
        loop.add_signal_handler(sig, handle_signal)

    await stop_event.wait()

    scheduler.shutdown(wait=False)
    await engine.dispose()
    logger.info("Worker stopped")


if __name__ == "__main__":
    asyncio.run(main())
