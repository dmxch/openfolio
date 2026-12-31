"""Symbolprüfung: passendes Yahoo-Symbol finden, Import korrigieren, Bestand melden."""
import uuid
from datetime import date, timedelta
from unittest.mock import AsyncMock, MagicMock

import pytest
from fastapi import HTTPException

from constants.exchange_suffix import is_thin_venue, split_suffix
from dateutils import utcnow
from models.position import AssetType, Position
from models.price_cache import PriceCache
from models.user import User
from services import cache, symbol_resolver_service as resolver
from services.bucket_service import create_system_buckets, get_liquid_default_bucket
from services.import_service import ParsedTransaction, enrich_transactions
from services.symbol_resolver_service import SymbolQuery
from tests.test_external_ui_parity import api_auth, rw_tokens
from tests.test_pending_orders_fill import auth, register_and_login

pytestmark = pytest.mark.asyncio

ISIN = "IE00TEST0001"


@pytest.fixture(autouse=True)
def _clean_cache():
    cache.clear()
    yield
    cache.clear()


@pytest.fixture
def market(monkeypatch):
    """Ersatz für Yahoo und OpenFIGI. ``listed``: Symbol -> Währung (None = unbekannt);
    fehlt ein Symbol, hat es keinen Kurs. ``down``: Symbole, bei denen Yahoo nicht antwortet."""
    m = MagicMock(listed={}, down=set(), search={}, figi={}, checked=[])

    async def recent(_db, symbol):
        m.checked.append(symbol)
        return None if symbol in m.down else symbol in m.listed

    async def figi(isins):
        return {i: m.figi.get(i, []) for i in isins}

    async def search(text):
        return [(s, f"Name {s}") for s in m.search.get(text, [])]

    monkeypatch.setattr(resolver, "has_recent_price", recent)
    monkeypatch.setattr(resolver, "_quote_currency", lambda s: m.listed.get(s))
    monkeypatch.setattr(resolver, "_figi_listings", figi)
    monkeypatch.setattr(resolver, "_yahoo_search", search)
    return m


async def _resolve(query):
    return (await resolver.resolve_symbols(None, [query]))[0]


class TestResolve:
    async def test_good_symbol_stays_without_a_search(self, market):
        market.listed = {"ABC.SW": "CHF"}
        result = await _resolve(SymbolQuery("ABC.SW", ISIN, "CHF"))
        assert (result["status"], result["symbol"]) == ("ok", "ABC.SW")
        assert market.checked == ["ABC.SW"]

    async def test_symbol_without_price_is_replaced_by_isin(self, market):
        market.listed = {"ABC.SW": "CHF"}
        market.figi = {ISIN: ["ABCD.DE", "ABC.SW"]}
        result = await _resolve(SymbolQuery("ABC", ISIN, "CHF"))
        assert (result["status"], result["symbol"], result["currency"]) == ("replaced", "ABC.SW", "CHF")

    async def test_price_in_another_currency_is_no_match(self, market):
        """Der stille Fall: Das Symbol hat einen Kurs, aber in der falschen Währung."""
        market.listed = {"ABC.L": "GBP", "ABC.SW": "CHF"}
        market.figi = {ISIN: ["ABC.L", "ABC.SW"]}
        assert (await _resolve(SymbolQuery("ABC.L", ISIN, "CHF")))["symbol"] == "ABC.SW"

    async def test_pence_counts_as_pounds(self, market):
        market.listed = {"ABC.L": "GBp"}
        assert (await _resolve(SymbolQuery("ABC.L", ISIN, "GBP")))["status"] == "ok"

    async def test_match_by_text_is_only_suggested(self, market):
        """Dasselbe Kürzel kann an einer anderen Börse ein anderes Unternehmen sein."""
        market.listed = {"ABC.SW": "CHF"}
        result = await _resolve(SymbolQuery("ABC", None, "CHF"))
        assert (result["status"], result["symbol"]) == ("no_price", "ABC")
        assert [a["symbol"] for a in result["alternatives"]] == ["ABC.SW"]
        assert result["alternatives"][0]["same_security"] is False

    async def test_same_code_hides_related_funds(self, market):
        market.listed = {"ABC.SW": "CHF", "OTHER.SW": "CHF"}
        market.search = {"Fund World": ["OTHER.SW", "ABC.SW"]}
        found = await resolver.find_alternatives(None, SymbolQuery("ABC.L", None, "CHF", "Fund World"))
        assert [a["symbol"] for a in found] == ["ABC.SW"]

    @pytest.mark.parametrize("listed, down", [({}, {"ABC.SW"}), ({"ABC.SW": None}, set())])
    async def test_yahoo_failure_changes_nothing(self, market, listed, down):
        market.listed, market.down = listed | {"XYZ.SW": "CHF"}, down
        market.figi = {ISIN: ["XYZ.SW"]}
        result = await _resolve(SymbolQuery("ABC.SW", ISIN, "CHF"))
        assert (result["status"], result["symbol"], result["alternatives"]) == ("unknown", "ABC.SW", [])

    async def test_timeout_is_not_reported_as_nothing_found(self, market, monkeypatch):
        clock = iter([0.0, 0.0])
        monkeypatch.setattr(resolver.time, "monotonic", lambda: next(clock, 1e6))
        assert (await _resolve(SymbolQuery("ABC.L", ISIN, "CHF")))["status"] == "unknown"
        clock = iter([0.0])
        with pytest.raises(HTTPException) as failed:
            await resolver.find_alternatives(None, SymbolQuery("ABC.L", None, "CHF"))
        assert failed.value.status_code == 503

    async def test_title_without_any_price(self, market):
        market.figi = {ISIN: ["ABC.SW", "ABC.DE"]}
        result = await _resolve(SymbolQuery("ABC.L", ISIN, "CHF"))
        assert (result["status"], result["alternatives"]) == ("no_price", [])

    async def test_number_of_checks_is_bounded(self, market):
        market.figi = {ISIN: [f"A{i}.DE" for i in range(50)]}
        market.search = {"ABC": [f"B{i}.DE" for i in range(50)]}
        await _resolve(SymbolQuery("ABC.L", ISIN, "EUR"))
        assert len(market.checked) <= 1 + 2 * resolver.MAX_CHECKS_PER_SYMBOL

    async def test_isin_as_symbol_is_used_as_isin(self, market):
        market.listed = {"ABC.SW": "CHF"}
        market.figi = {ISIN: ["ABC.SW"]}
        found = await resolver.find_alternatives(None, SymbolQuery(f"{ISIN}.SG"))
        assert [(a["symbol"], a["same_security"]) for a in found] == [("ABC.SW", True)]

    async def test_name_is_searched_without_issuer_and_cut_words(self, market):
        market.listed = {"XYZ.DE": "EUR"}
        market.search = {"Water Pumps": ["XYZ.DE"]}
        found = await resolver.find_alternatives(None, SymbolQuery("Q.SG", name="Issuer Water Pumps UC"))
        assert [a["symbol"] for a in found] == ["XYZ.DE"]


class TestFigiListings:
    async def test_maps_exchanges_and_survives_an_outage(self, monkeypatch):
        answer = MagicMock(json=lambda: [{"data": [
            {"ticker": "ABC", "exchCode": "SW"}, {"ticker": "A/B", "exchCode": "US"},
            {"ticker": "ABC", "exchCode": "??"}]}])
        client = MagicMock(post=AsyncMock(return_value=answer))
        monkeypatch.setattr(resolver, "get_async_client", lambda: client)
        for _ in range(2):
            assert await resolver._figi_listings([ISIN]) == {ISIN: ["ABC.SW", "A-B"]}
        assert client.post.await_count == 1
        answer.json = lambda: [{"error": "internal"}]
        assert await resolver._figi_listings(["IE00TEST0003"]) == {"IE00TEST0003": []}
        assert cache.get("figi:listings:IE00TEST0003") is None
        client.post.side_effect = ConnectionError("down")
        assert await resolver._figi_listings(["IE00TEST0002"]) == {}


class TestSuffix:
    @pytest.mark.parametrize("symbol, parts", [
        ("NESN.SW", ("NESN", ".SW")), ("BRK.B", ("BRK.B", "")), ("AAPL", ("AAPL", "")), ("Abc-Def.sw", ("Abc-Def", ".SW")),
    ])
    async def test_split(self, symbol, parts):
        assert split_suffix(symbol) == parts

    async def test_thin_venues(self):
        assert is_thin_venue("ABC.XC") and is_thin_venue("ABC.SG")
        assert not is_thin_venue("ABC.SW") and not is_thin_venue("AAPL")


def _txn(**kw):
    return ParsedTransaction(**{"date": "2026-01-05", "isin": ISIN, "shares": 1, "price_per_share": 10,
                                "total_chf": 10, "import_source": "swissquote_csv", "raw_symbol": "ABC", **kw})


@pytest.fixture
async def user(db):
    u = User(email="resolver@example.com", password_hash="x")
    db.add(u)
    await db.commit()
    u.bucket = await _bucket_id(db, u)
    return u


async def _bucket_id(db, user):
    await create_system_buckets(db, user.id)
    await db.commit()
    return (await get_liquid_default_bucket(db, user.id)).id


def _position(user, **kw):
    return Position(**{"user_id": user.id, "bucket_id": getattr(user, "bucket", None), "ticker": "ABC.L", "name": "Fonds", "type": AssetType.etf,
                       "currency": "CHF", "shares": 5, "cost_basis_chf": 50,
                       "created_at": utcnow() - timedelta(days=2), **kw})


class TestImportEnrichment:
    async def test_currency_comes_from_the_trade_not_the_dividend(self, db, user):
        rows = [_txn(type="dividend", currency="USD", ticker="ABC.L", fx_rate_to_chf=0.9),
                _txn(type="buy", currency="CHF", ticker="ABC.SW")]
        _, new = await enrich_transactions(rows, db, user_id=user.id)
        assert [(n["ticker"], n["yfinance_ticker"], n["currency"]) for n in new] == [("ABC.SW", "ABC.SW", "CHF")]

    @pytest.mark.parametrize("kw, matches", [
        ({}, True),
        ({"isin": "IE00OTHER001"}, False),
        # Gleiches Kürzel, andere Währung: kann ein anderes Unternehmen sein.
        ({"ticker": "ABC", "currency": "USD"}, False),
    ])
    async def test_position_without_isin_is_found_under_another_suffix(self, db, user, kw, matches):
        pos = _position(user, **kw)
        db.add(pos)
        await db.commit()
        [row], new = await enrich_transactions([_txn(type="buy", currency="CHF", ticker="ABC.SW")], db, user_id=user.id)
        assert (row.position_id == str(pos.id)) is matches
        assert bool(new) is not matches


    @pytest.mark.parametrize("held, row, matches", [
        # CFR in USD ist nicht CFR.SW in CHF, mit und ohne ISIN auf der Position.
        ({"isin": None}, {"type": "buy", "currency": "USD"}, False),
        ({"isin": "CH0000000001"}, {"type": "buy", "currency": "USD"}, False),
        ({"isin": "CH0000000001"}, {"type": "buy", "currency": "CHF"}, False),
        ({"isin": None}, {"type": "buy", "currency": "CHF"}, True),
        ({"isin": "CH0000000001"}, {"type": "buy", "currency": "CHF", "isin": None}, True),
        # Ausschüttung ohne Handel in der Datei: Die Währung sagt nichts.
        ({"isin": None}, {"type": "dividend", "currency": "USD"}, True),
    ])
    async def test_added_suffix_needs_the_same_security(self, db, user, held, row, matches):
        pos = _position(user, ticker="ABC.SW", **held)
        db.add(pos)
        await db.commit()
        txn = _txn(**{"ticker": "ABC", "raw_symbol": None, "import_source": "csv", "fx_rate_to_chf": 1, **row})
        [result], new = await enrich_transactions([txn], db, user_id=user.id)
        assert (result.position_id == str(pos.id)) is matches
        assert bool(new) is not matches


class TestIssues:
    @pytest.fixture
    async def setup(self, db, user):
        """Ein gesunder Titel setzt den Bezugstag, dazu eine Position nach Wunsch."""
        async def _setup(price_age=0, listed_in="CHF", **kw):
            today = date.today()
            db.add_all([PriceCache(ticker="REF.SW", date=today, close=1, currency="CHF", source="yahoo"),
                        _position(user, **kw)])
            if price_age is not None:
                db.add(PriceCache(ticker="ABC.L", date=today - timedelta(days=price_age), close=1,
                                  currency="CHF", source="yahoo"))
            await db.commit()
            if listed_in:
                cache.set("listing_currency:ABC.L", listed_in)
            return await resolver.list_symbol_issues(db, user.id)
        return _setup

    async def test_healthy_position(self, setup):
        assert await setup() == []

    @pytest.mark.parametrize("price_age", [None, 30])
    async def test_no_recent_price(self, setup, price_age):
        [issue] = await setup(price_age=price_age)
        assert (issue["reason"], issue["symbol"], issue["listing_currency"]) == ("no_price", "ABC.L", None)

    async def test_etf_in_foreign_currency(self, setup):
        [issue] = await setup(listed_in="GBP")
        assert (issue["reason"], issue["listing_currency"]) == ("currency_mismatch", "GBP")

    async def test_symbol_just_changed_gets_time_for_its_first_price(self, db, user, setup):
        [issue] = await setup(price_age=None)
        resolver.note_symbol_changed(uuid.UUID(issue["position_id"]))
        assert await resolver.list_symbol_issues(db, user.id) == []

    async def test_unknown_currency_is_no_issue(self, setup):
        assert await setup(listed_in=None) == []

    @pytest.mark.parametrize("kw", [
        {"shares": 0}, {"is_active": False}, {"type": AssetType.cash}, {"type": AssetType.crypto},
        {"pricing_mode": "manual", "price_source": "manual"}, {"created_at": utcnow()},
    ])
    async def test_ignored_positions(self, setup, kw):
        assert await setup(price_age=None, **kw) == []

    async def test_feed_outage_blames_no_symbol(self, db, user):
        old = date.today() - timedelta(days=20)
        db.add_all([_position(user), PriceCache(ticker="ABC.L", date=old, close=1, currency="CHF", source="yahoo")])
        await db.commit()
        assert await resolver.list_symbol_issues(db, user.id) == []

    async def test_worker_fills_the_currency(self, db, user, market):
        market.listed = {"ABC.L": "GBp"}
        db.add(_position(user))
        await db.commit()
        cache.set("quote_currency:ABC.L", "GBp")
        assert await resolver.warm_listing_currencies(db) == 1
        assert cache.get("listing_currency:ABC.L") == "GBP"


class TestRoutes:
    async def test_issues_are_scoped_to_the_user_inside_and_outside(self, client, db):
        db.add(PriceCache(ticker="REF.SW", date=date.today(), close=1, currency="CHF", source="yahoo"))
        await db.commit()
        _, token = await rw_tokens(client, "issues-owner@example.com")
        owner = await register_and_login(client, "issues-owner@example.com")
        other = await register_and_login(client, "issues-other@example.com")
        from sqlalchemy import select
        user = await db.scalar(select(User).where(User.email == "issues-owner@example.com"))
        db.add(_position(user, bucket_id=(await get_liquid_default_bucket(db, user.id)).id))
        await db.commit()

        url = "/portfolio/symbol-issues"
        internal = await client.get(f"/api{url}", headers=auth(owner))
        external = await client.get(f"/api/v1/external{url}", headers=api_auth(token))
        assert [i["ticker"] for i in internal.json()["issues"]] == ["ABC.L"]
        assert internal.json() == external.json()
        assert (await client.get(f"/api{url}", headers=auth(other))).json() == {"issues": []}

    async def test_alternatives_and_resolve_answer_alike(self, client, market):
        market.listed = {"ABC.SW": "CHF"}
        market.figi = {ISIN: ["ABC.SW"]}
        write_token, token = await rw_tokens(client, "resolve@example.com")
        jwt = await register_and_login(client, "resolve@example.com")
        params = {"isin": ISIN, "currency": "chf"}
        body = {"positions": [{"key": ISIN, "ticker": "ABC", "isin": ISIN, "currency": "CHF"}]}
        alternatives = [
            await client.get("/api/stock/abc/alternatives", params=params, headers=auth(jwt)),
            await client.get("/api/v1/external/stock/abc/alternatives", params=params, headers=api_auth(token)),
        ]
        resolved = [
            await client.post("/api/import/resolve-symbols", json=body, headers=auth(jwt)),
            await client.post("/api/v1/external/import/resolve-symbols", json=body, headers=api_auth(write_token)),
        ]
        assert [r.status_code for r in alternatives + resolved] == [200] * 4
        assert alternatives[0].json() == alternatives[1].json()
        assert alternatives[0].json()["alternatives"][0]["symbol"] == "ABC.SW"
        assert resolved[0].json() == resolved[1].json()
        assert (resolved[0].json()[0]["key"], resolved[0].json()[0]["symbol"]) == (ISIN, "ABC.SW")

    async def test_input_limits(self, client, market):
        jwt = await register_and_login(client, "resolve-422@example.com")
        item = {"key": "k", "ticker": "ABC", "currency": "CHF"}
        for positions in ([], [item] * 11):
            res = await client.post("/api/import/resolve-symbols", json={"positions": positions}, headers=auth(jwt))
            assert res.status_code == 422
        res = await client.get("/api/stock/ABC/alternatives", params={"currency": "C,F"}, headers=auth(jwt))
        assert res.status_code == 422
        assert market.checked == []
        assert (await client.get("/api/stock/ABC/alternatives")).status_code in (401, 403)

    async def test_ticker_with_space_does_not_reject_the_call(self, client, market):
        market.listed = {"BRK-B": "USD"}
        jwt = await register_and_login(client, "resolve-space@example.com")
        body = {"positions": [{"key": "k", "ticker": "BRK B", "currency": "USD"}]}
        res = await client.post("/api/import/resolve-symbols", json=body, headers=auth(jwt))
        assert [(r["status"], r["symbol"]) for r in res.json()] == [("ok", "BRK-B")]

    async def test_one_search_per_user(self, monkeypatch):
        monkeypatch.setattr(resolver, "_SLOT_WAIT_S", 0)
        monkeypatch.setattr(resolver.asyncio, "sleep", AsyncMock())
        first, second = uuid.uuid4(), uuid.uuid4()
        async with resolver.user_slot(None, first):
            async with resolver.user_slot(None, second):
                pass
            with pytest.raises(HTTPException) as refused:
                async with resolver.user_slot(None, first):
                    pass
        assert refused.value.status_code == 429
        async with resolver.user_slot(None, first):
            pass

    async def test_thin_venues_come_last_in_the_search(self, client, monkeypatch):
        quotes = [{"symbol": s, "shortname": s, "quoteType": "ETF"} for s in ("ABC.XC", "ABC.SG", "ABC.L", "ABC.SW")]
        monkeypatch.setattr("yf_patch.yf_search", lambda q: MagicMock(quotes=quotes))
        _, token = await rw_tokens(client, "thin@example.com")
        jwt = await register_and_login(client, "thin@example.com")
        for res in (await client.get("/api/stock/search?q=abc", headers=auth(jwt)),
                    await client.get("/api/v1/external/stock/search?q=abc", headers=api_auth(token))):
            assert [r["ticker"] for r in res.json()] == ["ABC.L", "ABC.SW", "ABC.XC", "ABC.SG"]


class TestSymbolChange:
    @pytest.mark.parametrize("change, reloads", [
        ({"yfinance_ticker": "ABC.SW"}, True),
        ({"yfinance_ticker": "ABC.L"}, False),
        ({"name": "Neuer Name"}, False),
        ({"yfinance_ticker": "ABC.SW", "pricing_mode": "manual", "price_source": "manual"}, False),
    ])
    async def test_only_a_new_symbol_reloads_price_and_history(self, client, monkeypatch, change, reloads):
        from api import positions
        from services import cache_service

        seed, regen = AsyncMock(), MagicMock()
        monkeypatch.setattr(cache_service, "trigger_position_price_seed", MagicMock())
        monkeypatch.setattr(cache_service, "seed_position_price_now", seed)
        monkeypatch.setattr(positions, "trigger_snapshot_regen", regen)
        jwt = await register_and_login(client, "symbol-change@example.com")
        created = await client.post("/api/portfolio/positions", headers=auth(jwt), json={
            "ticker": "ABC.L", "name": "Fonds", "type": "etf", "currency": "CHF", "shares": 5, "cost_basis_chf": 50})
        assert created.status_code == 201, created.text
        seed.reset_mock(), regen.reset_mock()

        res = await client.put(f"/api/portfolio/positions/{created.json()['id']}", json=change, headers=auth(jwt))

        assert res.status_code == 200, res.text
        assert (seed.called, regen.called) == (reloads, reloads)
        if reloads:
            assert regen.call_args.args[1] == date.min

    async def test_seed_drops_the_summary_without_the_new_price(self, db, user, monkeypatch):
        from services import cache_service
        from tests.conftest import TestSession

        pos = _position(user)
        db.add(pos)
        await db.commit()
        monkeypatch.setattr(cache_service, "async_session", TestSession)
        monkeypatch.setattr(cache_service, "seed_position_price", AsyncMock())
        monkeypatch.setattr(cache_service, "backfill_price_history", AsyncMock())
        cache.set(f"portfolio_summary:{user.id}", {"alt": True})
        await cache_service.seed_position_price_now(pos.id, 5)
        assert cache.get(f"portfolio_summary:{user.id}") is None
