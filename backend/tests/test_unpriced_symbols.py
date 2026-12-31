"""Titel ohne aktuellen Kurs: Prüfung vor dem Anlegen, Erstabruf danach, Betreiber-Mail.

Auslöser: Die Symbolsuche bietet Handelsplätze an, für die Yahoo zwar einen letzten
Kurs nennt, im Zeitraum des laufenden Abrufs aber keinen Tageskurs liefert.
"""
from datetime import date, timedelta
from unittest.mock import AsyncMock, MagicMock

import pandas as pd
import pytest
from yfinance.exceptions import YFRateLimitError

from models.price_cache import PriceCache
from services import cache, cache_service, price_staleness_service
from tests.test_external_ui_parity import api_auth, rw_tokens
from tests.test_pending_orders_fill import _create_order, _patch_yfinance, auth, register_and_login

pytestmark = pytest.mark.asyncio

SYMBOL = "DEAD.XC"


@pytest.fixture(autouse=True)
def _clean_cache():
    keys = (f"recent_price:{SYMBOL}", price_staleness_service._REPORTED_MISSING_KEY)
    for key in keys:
        cache.delete(key)
    yield
    for key in keys:
        cache.delete(key)


def _chart(*closes, error: str | None = None) -> dict:
    """Antwort von Yahoos Chart-API für ein Symbol."""
    if error is not None:
        return {"chart": {"result": None, "error": {"code": "x", "description": error}}}
    start = 1798185600
    values = list(closes)
    quote = {k: values for k in ("open", "high", "low", "close")} | {"volume": [1] * len(values)}
    result = {
        "meta": {"currency": "EUR", "symbol": SYMBOL, "instrumentType": "ETF",
                 "exchangeTimezoneName": "Europe/London", "timezone": "GMT", "gmtoffset": 0,
                 "validRanges": ["1d", "5d"], "regularMarketPrice": 56.3, "priceHint": 2,
                 "currentTradingPeriod": {"regular": {"start": start, "end": start + 30600}}},
        "indicators": {"quote": [quote if values else {}], "adjclose": [{"adjclose": values}]},
    }
    if values:
        result["timestamp"] = [start + 86400 * i for i in range(len(values))]
    return {"chart": {"result": [result], "error": None}}


@pytest.fixture
def yahoo(monkeypatch):
    """Ersetzt nur den HTTP-Abruf. Das echte yfinance läuft mit, samt seinem Umgang
    mit Fehlern: Ein Mock weiter oben hat hier einen Fehler verdeckt."""
    from yfinance.data import YfData

    get = MagicMock()
    monkeypatch.setattr(YfData, "get", lambda self, *a, **kw: get(*a, **kw))

    def answer(body=None, *, fails: Exception | None = None):
        get.side_effect = fails
        get.return_value = MagicMock(text="{}", json=lambda: body)
        return get
    return answer


class TestHasRecentPrice:
    @pytest.mark.parametrize("closes, expected", [
        ((56.3,), True),
        ((None, 56.3), True),
        ((), False),
        ((None,), False),
        ((0.0,), False),
    ])
    async def test_result_follows_the_daily_closes(self, db, yahoo, closes, expected):
        yahoo(_chart(*closes))
        assert await cache_service.has_recent_price(db, SYMBOL) is expected

    async def test_unknown_symbol_has_no_price(self, db, yahoo):
        yahoo(_chart(error="No data found, symbol may be delisted"))
        assert await cache_service.has_recent_price(db, SYMBOL) is False

    @pytest.mark.parametrize("failure", [
        {"fails": YFRateLimitError()},
        {"fails": ConnectionError("down")},
        {"body": {"status_code": 503}},
        {"body": _chart(error="Internal server error")},
    ])
    async def test_yahoo_failure_is_unknown_and_not_cached(self, db, yahoo, failure):
        """Sonst warnte der Dialog bei einem Rate-Limit vor jedem gesunden Titel."""
        yahoo(**failure)
        assert await cache_service.has_recent_price(db, SYMBOL) is None
        yahoo(_chart(56.3))
        assert await cache_service.has_recent_price(db, SYMBOL) is True

    async def test_asks_for_the_same_period_as_the_refresh(self, db, monkeypatch):
        """Ein längerer Zeitraum fände alte Kurse und meldete Titel als bepreist,
        die der laufende Abruf nie findet."""
        history = MagicMock(return_value=pd.DataFrame())
        download = MagicMock(return_value=pd.DataFrame())
        monkeypatch.setattr(cache_service, "yf_history_strict", history)
        monkeypatch.setattr(cache_service, "yf_download", download)
        await cache_service.has_recent_price(db, SYMBOL)
        cache_service._download_yahoo_batch([SYMBOL])
        assert history.call_args.args == (SYMBOL, download.call_args.kwargs["period"])

    async def test_second_check_uses_the_cache(self, db, yahoo):
        get = yahoo(_chart())
        assert await cache_service.has_recent_price(db, SYMBOL) is False
        calls = get.call_count
        assert await cache_service.has_recent_price(db, SYMBOL) is False
        assert get.call_count == calls > 0

    async def test_no_transaction_stays_open_during_the_request(self, db, monkeypatch):
        states = []
        monkeypatch.setattr(cache_service, "yf_history_strict",
                            lambda *a: states.append(db.in_transaction()) or pd.DataFrame())
        await cache_service.has_recent_price(db, SYMBOL)
        assert states == [False]

    @pytest.mark.parametrize("age_days, asks_yahoo", [(1, False), (30, True)])
    async def test_only_a_fresh_stored_price_saves_the_request(self, db, yahoo, age_days, asks_yahoo):
        get = yahoo(_chart())
        db.add(PriceCache(ticker=SYMBOL, date=date.today() - timedelta(days=age_days),
                          close=5.0, currency="EUR", source="yahoo"))
        await db.commit()
        assert await cache_service.has_recent_price(db, SYMBOL) is (not asks_yahoo)
        assert get.called is asks_yahoo


class TestPriceCheckRoute:
    @pytest.mark.parametrize("found", [True, False, None])
    async def test_internal_and_external_answer_alike(self, client, monkeypatch, found):
        from api import stock

        email = f"price-check-{found}@example.com"
        _, read_token = await rw_tokens(client, email)
        login = await register_and_login(client, f"jwt-{email}")
        check = AsyncMock(return_value=found)
        monkeypatch.setattr(stock, "has_recent_price", check)
        monkeypatch.setattr(cache_service, "has_recent_price", check)

        internal = await client.get("/api/stock/dead.xc/price-check", headers=auth(login))
        external = await client.get("/api/v1/external/stock/dead.xc/price-check", headers=api_auth(read_token))

        assert internal.status_code == external.status_code == 200
        assert internal.json() == external.json() == {"ticker": SYMBOL, "has_recent_price": found}

    async def test_requires_login_and_a_single_symbol(self, client):
        assert (await client.get("/api/stock/AAPL/price-check")).status_code in (401, 403)
        jwt = await register_and_login(client, "price-check-422@example.com")
        res = await client.get("/api/stock/AAPL,MSFT/price-check", headers=auth(jwt))
        assert res.status_code == 422


class TestEditDialogTestButton:
    PRICE = {"price": 56.3, "currency": "GBP", "change_pct": 0}

    @pytest.mark.parametrize("recent, price, ok, text", [
        (True, PRICE, True, None),
        (False, PRICE, False, "Kein aktueller Kurs für 'DEAD.XC' gefunden"),
        (None, PRICE, False, "gerade nicht prüfen"),
        (True, None, False, "gerade nicht prüfen"),
    ])
    async def test_old_last_price_is_no_success(self, client, monkeypatch, recent, price, ok, text):
        from api import positions

        jwt = await register_and_login(client, f"test-button-{recent}-{ok}-{price is None}@example.com")
        created = await client.post(
            "/api/portfolio/positions", headers=auth(jwt),
            json={"ticker": SYMBOL, "name": "Testfonds", "type": "etf", "currency": "GBP"},
        )
        assert created.status_code == 201, created.text
        lookup = MagicMock(return_value=price)
        monkeypatch.setattr(positions, "has_recent_price", AsyncMock(return_value=recent))
        monkeypatch.setattr(positions, "get_stock_price", lookup)

        res = await client.get(
            f"/api/portfolio/positions/{created.json()['id']}/test-price",
            params={"yfinance_ticker": SYMBOL}, headers=auth(jwt),
        )

        body = res.json()
        assert res.status_code == 200 and body["ok"] is ok
        if ok:
            assert (body["price"], body["currency"]) == (56.3, "GBP")
        else:
            assert text in body["error"]
        # Der alte Kurs darf nicht in den geteilten Kurs-Cache gelangen.
        assert lookup.called is (recent is True)


class TestSeedForNewPositions:
    @pytest.fixture
    def seeded(self, client, monkeypatch):
        calls: list = []
        monkeypatch.setattr(cache_service, "trigger_position_price_seed", calls.append)
        return calls

    async def _position_ids(self, client, jwt) -> list[str]:
        res = await client.get("/api/transactions", headers=auth(jwt))
        return [t["position_id"] for t in res.json()["items"]]

    async def test_transaction_seeds_only_the_new_position(self, client, monkeypatch, seeded):
        await _patch_yfinance(monkeypatch)
        jwt = await register_and_login(client, "seed-txn@example.com")
        body = {"ticker": "AAPL", "type": "buy", "date": date.today().isoformat(),
                "shares": 1, "price_per_share": 100, "currency": "USD"}
        for _ in range(2):
            res = await client.post("/api/transactions", json=body, headers=auth(jwt))
            assert res.status_code == 201, res.text
        assert [str(i) for i in seeded] == list(set(await self._position_ids(client, jwt)))

    async def test_order_fill_seeds_only_the_new_position(self, client, monkeypatch, seeded):
        await _patch_yfinance(monkeypatch)
        jwt = await register_and_login(client, "seed-fill@example.com")
        for _ in range(2):
            order = await _create_order(client, jwt)
            res = await client.post(
                f"/api/orders/pending/{order['id']}/fill", headers=auth(jwt),
                json={"price_per_share": 100, "fill_date": date.today().isoformat()},
            )
            assert res.status_code == 200, res.text
        assert [str(i) for i in seeded] == list(set(await self._position_ids(client, jwt)))

    async def test_external_order_fill_seeds_the_new_position(self, client, monkeypatch, seeded):
        await _patch_yfinance(monkeypatch)
        write_token, _ = await rw_tokens(client, "seed-ext-fill@example.com")
        base = "/api/v1/external/pending-orders"
        order = await client.post(
            base, headers=api_auth(write_token),
            json={"ticker": "AAPL", "side": "buy", "shares": 1, "limit_price": 100},
        )
        res = await client.post(
            f"{base}/{order.json()['id']}/fill", headers=api_auth(write_token),
            json={"price_per_share": 100, "fill_date": date.today().isoformat()},
        )
        assert res.status_code == 200, res.text
        assert len(seeded) == 1


OUTDATED = {"ticker": "OLD.SW", "display": ["OLD.SW"], "latest": "2026-12-01", "days_stale": 27}
MISSING = {"ticker": SYMBOL, "display": [SYMBOL], "latest": None, "days_stale": None}


class TestAlertMail:
    @pytest.mark.parametrize("stale, subject, headings", [
        ([OUTDATED], "OpenFolio: 1 Ticker mit veraltetem Kurs", ("Kurs veraltet (1)",)),
        ([MISSING], "OpenFolio: 1 Ticker ohne Kurs", ("Kein Kurs gespeichert (1)",)),
        ([MISSING, OUTDATED], "OpenFolio: 1 Ticker mit veraltetem Kurs, 1 Ticker ohne Kurs",
         ("Kurs veraltet (1)", "Kein Kurs gespeichert (1)")),
    ])
    async def test_mail_names_only_the_causes_that_apply(self, monkeypatch, stale, subject, headings):
        report = {"stale": stale, "stale_count": len(stale), "total_monitored": 55,
                  "reference_date": "2026-12-28", "feed_lag_days": 0, "feed_outage": False}
        send = AsyncMock(return_value=True)
        monkeypatch.setattr(price_staleness_service, "check_price_staleness", AsyncMock(return_value=report))
        monkeypatch.setattr(price_staleness_service, "has_smtp_configured", lambda: True)
        monkeypatch.setattr(price_staleness_service.settings, "admin_email", "ops@example.com")
        monkeypatch.setattr(price_staleness_service, "send_email", send)

        await price_staleness_service.run_staleness_check_with_alert(None)

        mail = send.await_args.kwargs
        assert mail["subject"] == subject
        for heading in ("Kurs veraltet (1)", "Kein Kurs gespeichert (1)"):
            assert (heading in mail["body_html"]) == (heading in headings)
        assert ("umbenannt oder delisted" in mail["body_html"]) == (OUTDATED in stale)


class TestMissingPriceIsMailedOnce:
    @pytest.fixture
    def run(self, monkeypatch):
        send = AsyncMock(return_value=True)
        monkeypatch.setattr(price_staleness_service, "has_smtp_configured", lambda: True)
        monkeypatch.setattr(price_staleness_service.settings, "admin_email", "ops@example.com")
        monkeypatch.setattr(price_staleness_service, "send_email", send)

        async def _run(*stale, outage=False):
            """Ein Tageslauf. Liefert den Text der Mail oder None."""
            send.reset_mock()
            report = {"stale": list(stale), "stale_count": len(stale), "total_monitored": 55,
                      "reference_date": "2026-12-28", "feed_lag_days": 9 if outage else 0, "feed_outage": outage}
            monkeypatch.setattr(price_staleness_service, "check_price_staleness", AsyncMock(return_value=report))
            await price_staleness_service.run_staleness_check_with_alert(None)
            return send.await_args.kwargs["body_html"] if send.await_args else None
        _run.send = send
        return _run

    async def test_second_day_is_silent_and_a_new_ticker_is_not(self, run):
        other = {**MISSING, "ticker": "NEW.XC", "display": ["NEW.XC"]}
        assert SYMBOL in await run(MISSING)
        assert await run(MISSING) is None
        body = await run(MISSING, other)
        assert "NEW.XC" in body and SYMBOL not in body
        assert "Schon gemeldet und weiter ohne Kurs: 1." in body

    async def test_outdated_price_is_mailed_every_day(self, run):
        for _ in range(2):
            assert "OLD.SW" in await run(OUTDATED, MISSING)

    async def test_ticker_that_recovered_counts_as_new_again(self, run):
        await run(MISSING)
        assert await run() is None
        assert SYMBOL in await run(MISSING)

    async def test_failed_mail_is_repeated(self, run):
        run.send.return_value = False
        await run(MISSING)
        run.send.return_value = True
        assert SYMBOL in await run(MISSING)

    async def test_feed_outage_is_always_mailed(self, run):
        await run(MISSING)
        assert "Kurs-Feed steht" in await run(MISSING, outage=True)
