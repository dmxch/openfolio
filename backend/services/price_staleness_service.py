"""Price-staleness guard — detect active positions whose latest cached price
has gone stale (silent feed death).

Catches the failure mode where a single ticker's yfinance feed dies while the
rest keep refreshing — invisible without a guard until performance / MRS /
score quietly run on a frozen price. Real case that motivated this: Roche's
Genussschein ``ROG.SW`` was converted to a participation certificate at the
2026-03-10 AGM; Yahoo dropped ``ROG.SW`` around 2026-05-19 and the position ran
17 days on a stale price before anyone noticed (siehe ``docs/research/SPIKE_SIX_COVERAGE.md``).

Mirrors the sector-rotation stale-check pattern: WARNING-log always, operator
email when stale tickers are present and SMTP is configured.
"""
from __future__ import annotations

import html
import logging
from datetime import date

from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession

from config import settings
from models.position import AssetType, Position, has_manual_price
from models.price_cache import PriceCache
from models.watchlist import WatchlistItem
from services import cache
from services.email_service import has_smtp_configured, send_email

logger = logging.getLogger(__name__)

# Calendar-day lag (relative to the freshest monitored ticker) beyond which a
# position's price counts as stale. 5 absorbs weekends + a single holiday + the
# ~1d yfinance lag; the Roche case was 17d, caught comfortably. Measuring
# against the freshest peer (not "today") auto-absorbs weekends/exchange
# holidays, so no business-day calendar is needed.
STALE_THRESHOLD_DAYS = 5

# Types priced outside the yahoo price_cache path (own pipelines or no live
# price): cash, pension, private equity, crypto (CoinGecko), precious metals.
_SKIP_TYPES = {
    AssetType.cash,
    AssetType.pension,
    AssetType.private_equity,
    AssetType.crypto,
}


async def check_price_staleness(db: AsyncSession, today: date | None = None) -> dict:
    """Find yahoo-priced holdings & watchlist items whose price_cache is stale.

    Monitors held positions (``shares > 0``) plus active watchlist items —
    both run through the same yahoo refresh, so a dead symbol on either goes
    silently stale. Crypto/metals/cash/pension/PE are priced outside price_cache
    and skipped. Manually priced positions are skipped too: the refresh does
    not load them.

    Staleness is measured relative to the freshest monitored ticker — the
    "market is fresh up to here" reference — which auto-absorbs weekends and
    exchange holidays. Tickers with no price_cache row at all count as stale.

    The peer reference is relative: if the whole feed stops, the freshest
    ticker is old too and nothing lags behind it. ``feed_outage`` therefore
    compares the freshest ticker with ``today`` (default: ``date.today()``).

    price_cache is global, so a dead feed affects every user; the check runs on
    the union across all users and alerts the operator (not per-user).
    """
    result = await db.execute(select(Position).where(Position.is_active.is_(True)))
    positions = result.scalars().all()

    # yf_ticker -> set of display tickers that resolve to it
    monitored: dict[str, set[str]] = {}
    for pos in positions:
        # Krypto steht in _SKIP_TYPES. Eine coingecko_id bei einem anderen Typ
        # ist ein Altbestand: die Position laeuft ueber Yahoo und wird ueberwacht.
        if pos.type in _SKIP_TYPES or pos.gold_org:
            continue
        # Von Hand bepreiste Positionen laedt der Worker nicht (collect_all_tickers).
        # Ihre price_cache-Zeile altert, ohne dass der Feed ausgefallen ist: der
        # Guard wuerde sie jeden Morgen falsch melden. pricing_mode manual allein
        # genuegt nicht: solche Positionen laedt der Worker weiter.
        if has_manual_price(pos):
            continue
        # Nur tatsaechlich gehaltene Positionen (shares > 0). Geschlossene
        # Positionen bleiben oft is_active=true mit 0 Shares; ihr Kurs ist fuer
        # den Operator nicht handlungsrelevant (0 Shares -> 0 Wert), und ein
        # totes Symbol dort wuerde den Guard taeglich falsch alarmieren.
        if float(pos.shares or 0) <= 0:
            continue
        yf = pos.yfinance_ticker or pos.ticker
        if not yf:
            continue
        monitored.setdefault(yf, set()).add(pos.ticker)

    # Watchlist-Items: kein Wert-Impact, aber sie laufen im selben yahoo-Refresh,
    # und ein totes Symbol (z.B. BRK.B statt BRK-B) wirft still 60-s-Fehler und
    # liefert keinen Screening-Kurs. Crypto wird via CoinGecko bepreist (nicht im
    # price_cache unter ticker) → überspringen.
    wl = (await db.execute(select(WatchlistItem).where(WatchlistItem.is_active.is_(True)))).scalars().all()
    for item in wl:
        if item.type in _SKIP_TYPES or not item.ticker:
            continue
        monitored.setdefault(item.ticker, set()).add(f"{item.ticker} (Watchlist)")

    if not monitored:
        return {"stale": [], "stale_count": 0, "total_monitored": 0, "no_data": True}

    rows = (
        await db.execute(
            select(PriceCache.ticker, func.max(PriceCache.date))
            .where(PriceCache.ticker.in_(list(monitored.keys())))
            .group_by(PriceCache.ticker)
        )
    ).all()
    latest_by_ticker = {t: d for t, d in rows}

    fresh_dates = [d for d in latest_by_ticker.values() if d is not None]
    if not fresh_dates:
        # No price data at all for any monitored ticker — refresh itself is broken.
        return {"stale": [], "stale_count": 0, "total_monitored": len(monitored), "no_data": True}
    reference = max(fresh_dates)
    # Gesamtausfall: der frischeste Ticker selbst ist aelter als die Schwelle.
    feed_lag_days = ((today or date.today()) - reference).days
    feed_outage = feed_lag_days > STALE_THRESHOLD_DAYS

    stale = []
    for yf, display in monitored.items():
        latest = latest_by_ticker.get(yf)
        if latest is None:
            stale.append({"ticker": yf, "display": sorted(display), "latest": None, "days_stale": None})
        else:
            days = (reference - latest).days
            if days > STALE_THRESHOLD_DAYS:
                stale.append(
                    {"ticker": yf, "display": sorted(display), "latest": latest.isoformat(), "days_stale": days}
                )

    # Missing data first, then most-stale first.
    stale.sort(key=lambda s: -(s["days_stale"] if s["days_stale"] is not None else 10**9))

    return {
        "stale": stale,
        "stale_count": len(stale),
        "total_monitored": len(monitored),
        "reference_date": reference.isoformat(),
        "feed_lag_days": feed_lag_days,
        "feed_outage": feed_outage,
    }


# Titel ohne jeden Kurs meldet die Mail nur einmal: Das Symbol ändert der Nutzer in der
# App, der Betreiber kann nichts tun. Im Cache statt in der DB, weil ein Verlust höchstens
# eine zusätzliche Mail kostet.
_REPORTED_MISSING_KEY = "price_staleness:reported_missing"
_REPORTED_MISSING_TTL_S = 60 * 86400


def _drop_reported_missing(report: dict) -> dict:
    """Bericht ohne die Titel ohne Kurs, die eine frühere Mail schon genannt hat."""
    reported = set(cache.get(_REPORTED_MISSING_KEY) or [])
    stale = [s for s in report["stale"] if s["latest"] is not None or s["ticker"] not in reported]
    return {**report, "stale": stale, "known_missing": len(report["stale"]) - len(stale)}


def _remember_missing(report: dict, *, mail_sent: bool) -> None:
    """Merkt sich die gemeldeten Titel. Einer mit neuem Kurs fällt heraus und zählt
    später wieder als neu; ein ungemeldeter bleibt es, bis eine Mail durchgeht."""
    missing = {s["ticker"] for s in report["stale"] if s["latest"] is None}
    if not mail_sent:
        missing &= set(cache.get(_REPORTED_MISSING_KEY) or [])
    cache.set(_REPORTED_MISSING_KEY, sorted(missing), ttl=_REPORTED_MISSING_TTL_S)


def _split_stale(report: dict) -> tuple[list[dict], list[dict]]:
    """(veraltet, ohne gespeicherten Kurs): zwei Ursachen, zwei Abschnitte in der Mail."""
    outdated = [s for s in report["stale"] if s["latest"] is not None]
    missing = [s for s in report["stale"] if s["latest"] is None]
    return outdated, missing


_TH = "padding:6px 12px;border:1px solid #333;background:#0f0f23;"


def _ticker_table(entries: list[dict]) -> str:
    # Die Ticker stammen aus Positionen und Watchlists aller Nutzer, die Mail
    # geht an den Betreiber — ohne Escaping schleust ein Nutzer dort HTML ein.
    rows = "".join(
        f'<tr>'
        f'<td style="padding:6px 12px;border:1px solid #333;"><code>{html.escape(str(s["ticker"]))}</code></td>'
        f'<td style="padding:6px 12px;border:1px solid #333;">{html.escape(", ".join(s["display"]))}</td>'
        f'<td style="padding:6px 12px;border:1px solid #333;text-align:right;">'
        f'{"keine Daten" if s["latest"] is None else html.escape(str(s["latest"]))}</td>'
        f'<td style="padding:6px 12px;border:1px solid #333;text-align:right;">'
        f'{"—" if s["days_stale"] is None else str(s["days_stale"]) + " Tage"}</td>'
        f'</tr>'
        for s in entries
    )
    return f"""
      <table style="border-collapse:collapse;margin:16px 0;">
        <thead><tr>
          <th style="{_TH}">yfinance-Ticker</th>
          <th style="{_TH}">Position</th>
          <th style="{_TH}">Letzter Kurs</th>
          <th style="{_TH}">Alter</th>
        </tr></thead>
        <tbody>{rows}</tbody>
      </table>"""


def _build_alert_html(report: dict) -> str:
    outdated, missing = _split_stale(report)
    known = f' Schon gemeldet und weiter ohne Kurs: {report["known_missing"]}.' if report.get("known_missing") else ""
    outage = ""
    if report.get("feed_outage"):
        outage = (
            f'<p style="line-height:1.6;color:#F59E0B;"><b>Der gesamte Kurs-Feed steht.</b> '
            f'Der frischeste Kurs aller {report["total_monitored"]} überwachten Ticker ist '
            f'{report["feed_lag_days"]} Tage alt (Stand {report["reference_date"]}). '
            f'Prüfe den Worker und den Yahoo-Abruf.</p>'
        )
    sections = ""
    if outdated:
        sections += f"""
      <h3 style="color:#e0e0e0;margin-bottom:0;">Kurs veraltet ({len(outdated)})</h3>
      <p style="line-height:1.6;">
        Der letzte gespeicherte Kurs liegt mehr als {STALE_THRESHOLD_DAYS} Tage hinter dem
        frischesten Ticker (Stand <b>{report["reference_date"]}</b>). Wahrscheinlichste
        Ursache: Das yfinance-Symbol wurde umbenannt oder delisted (z.B. Titel-Umwandlung).
        Bis das behoben ist, laufen Performance, MRS und Score auf einem eingefrorenen Preis.
      </p>{_ticker_table(outdated)}"""
    if missing:
        sections += f"""
      <h3 style="color:#e0e0e0;margin-bottom:0;">Kein Kurs gespeichert ({len(missing)})</h3>
      <p style="line-height:1.6;">
        Für diese Ticker liegt kein einziger Kurs vor. Wahrscheinlichste Ursache: Yahoo
        liefert für das gewählte Symbol keine aktuellen Tageskurse, etwa bei einem
        Handelsplatz mit wenig Handel. Meist hilft das Symbol eines anderen
        Handelsplatzes. Bis dahin zeigt eine Position ihren Einstandswert statt des Marktwerts.
        Wer den Titel hält, sieht in der App einen Hinweis mit Vorschlägen. Diese Mail nennt
        ihn nur einmal.
      </p>{_ticker_table(missing)}"""
    return f"""
    <div style="background:#1a1a2e;color:#e0e0e0;padding:32px;font-family:sans-serif;max-width:760px;margin:0 auto;border-radius:12px;">
      <h2 style="color:#F59E0B;margin-top:0;">OpenFolio: Kurse fehlen oder sind veraltet</h2>
      {outage}
      {sections}
      <p style="color:#9ca3af;font-size:13px;line-height:1.5;">
        Überwachte Ticker total: {report["total_monitored"]}.{known}
        Quelle: <code>backend/services/price_staleness_service.py</code>.
      </p>
      <hr style="border:none;border-top:1px solid #333;margin:24px 0;">
      <p style="color:#6b7280;font-size:12px;">OpenFolio — Price Staleness Detection</p>
    </div>
    """


async def run_staleness_check_with_alert(db: AsyncSession) -> dict:
    """Run the staleness check and email an alert if stale tickers are present.

    Recipient: ``settings.alert_email_to`` (preferred) or ``settings.admin_email``.
    If neither is set or SMTP is not configured, logs a WARNING and returns the
    report regardless — the cron stays useful even on a fresh install.
    """
    report = await check_price_staleness(db)

    if report.get("no_data"):
        logger.warning(
            "price-staleness check: no price_cache data for %d monitored tickers — refresh may be failing",
            report["total_monitored"],
        )
        return report

    if report.get("feed_outage"):
        logger.warning(
            "price-staleness check: whole feed stale — freshest of %d monitored tickers is %d days old (%s)",
            report["total_monitored"],
            report["feed_lag_days"],
            report["reference_date"],
        )
    elif report["stale_count"] == 0:
        logger.info(
            "price-staleness check: 0 stale across %d monitored tickers (reference %s)",
            report["total_monitored"],
            report["reference_date"],
        )
        _remember_missing(report, mail_sent=False)
        return report

    if report["stale_count"]:
        logger.warning(
            "price-staleness check: %d stale tickers (reference %s): %s",
            report["stale_count"],
            report["reference_date"],
            ", ".join(f"{s['ticker']}({s['days_stale'] if s['days_stale'] is not None else 'no-data'})" for s in report["stale"]),
        )

    recipient = settings.alert_email_to or settings.admin_email
    if not recipient or not has_smtp_configured():
        logger.warning("price-staleness check: SMTP/recipient not configured — alert not sent")
        return report

    mail_report = _drop_reported_missing(report)
    if not mail_report["stale"] and not report.get("feed_outage"):
        _remember_missing(report, mail_sent=False)
        logger.info("price-staleness check: all tickers without a price already reported — no mail")
        return report

    if report.get("feed_outage"):
        subject = f"OpenFolio: Kurs-Feed steht seit {report['feed_lag_days']} Tagen"
    else:
        outdated, missing = _split_stale(mail_report)
        parts = []
        if outdated:
            parts.append(f"{len(outdated)} Ticker mit veraltetem Kurs")
        if missing:
            parts.append(f"{len(missing)} Ticker ohne Kurs")
        subject = "OpenFolio: " + ", ".join(parts)
    sent = await send_email(
        to=recipient,
        subject=subject,
        body_html=_build_alert_html(mail_report),
    )
    _remember_missing(report, mail_sent=bool(sent))
    report["email_sent"] = bool(sent)
    return report
