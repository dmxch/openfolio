"""Shiller PE: Monats-CSV mit Tageskurs, letzter gespeicherter Wert als Rückfall."""

import asyncio
from datetime import date, datetime, timedelta

import pytest
import pytest_asyncio

import services.cache_service as cache_service
import services.price_service as price_service
from models.macro_indicator_cache import MacroIndicatorCache
from services import cache
from services import macro_indicators_service as macro
from tests.conftest import TestSession

pytestmark = pytest.mark.asyncio

NOW = datetime(2026, 12, 30, 12, 0)
HEADER = "Date,SP500,Dividend,Earnings,Consumer Price Index,Long Interest Rate,Real Price,Real Dividend,Real Earnings,PE10\n"
CSV = HEADER + (
    "2026-11-01,7390.204,,,337.8,4.97,7393.33,,,38.37\n"
    "2026-12-01,7400.0,,,337.94,5.07,7400.0,,,38.0\n"
)


@pytest_asyncio.fixture(autouse=True)
async def env(monkeypatch):
    monkeypatch.setattr(cache, "_get_redis", lambda: None)
    cache._mem_clear()
    monkeypatch.setattr(macro, "utcnow", lambda: NOW)
    monkeypatch.setattr(macro, "async_session", TestSession)
    monkeypatch.setattr(macro, "_fetch_lock", asyncio.Lock())
    _use_price(monkeypatch, 7770.0)
    yield
    cache._mem_clear()


def _use_price(monkeypatch, price: float | None) -> None:
    result = None if price is None else {"price": price, "currency": "USD", "stale": True, "date": "2026-12-29"}

    def _cached_price(ticker: str, fallback_days: int = 2) -> dict | None:
        # Ein anderer Ticker (etwa SPY) laege um den Faktor 10 daneben.
        return result if (ticker, fallback_days) == ("^GSPC", 5) else None

    monkeypatch.setattr(cache_service, "get_cached_price_sync", _cached_price)


def _use_csv(monkeypatch, text: str | Exception) -> list[str]:
    calls: list[str] = []

    async def _fetch(url, **kwargs):
        calls.append(url)
        if isinstance(text, Exception):
            raise text
        return text

    monkeypatch.setattr(macro, "fetch_text", _fetch)
    return calls


async def _store(value: float | None, *, days_ago: int, raw: dict | None = None) -> None:
    async with TestSession() as db:
        db.add(MacroIndicatorCache(
            indicator="shiller_pe", value=value, status="red", raw_data=raw,
            fetched_at=NOW - timedelta(days=days_ago), expires_at=NOW,
        ))
        await db.commit()


async def _stored() -> MacroIndicatorCache | None:
    async with TestSession() as db:
        return await db.get(MacroIndicatorCache, "shiller_pe")


async def test_scales_monthly_value_with_current_price(monkeypatch):
    calls = _use_csv(monkeypatch, CSV)
    result = await macro._fetch_shiller_pe()
    assert result["value"] == pytest.approx(38.0 * 7770 / 7400)
    assert result["as_of"] == "2026-12-29"
    assert result["is_fallback"] is False

    # Die Basis ist gecacht, der Kurs nicht.
    _use_price(monkeypatch, 7400.0)
    assert (await macro._fetch_shiller_pe())["value"] == pytest.approx(38.0)
    assert len(calls) == 1


@pytest.mark.parametrize("pe10", ["", "NA", "nan", "inf", "0", "-3"])
async def test_skips_rows_without_usable_pe10(pe10):
    basis = macro._parse_shiller_basis(CSV + f"2026-12-15,7500,,,,,,,,{pe10}\n")
    assert basis == {"pe10": 38.0, "sp500": 7400.0, "month": "2026-12-01"}


@pytest.mark.parametrize("text", ["", HEADER, "<html>Not found</html>", HEADER + "kaputt,7400,,,,,,,,38\n"])
async def test_rejects_unusable_files(text):
    with pytest.raises(ValueError):
        macro._parse_shiller_basis(text)


async def test_rejects_basis_that_is_too_old():
    limit = NOW.date() - timedelta(days=macro.SHILLER_BASIS_MAX_AGE_DAYS)
    row = HEADER + "{},7400,,,,,,,,38\n"
    assert macro._parse_shiller_basis(row.format(limit))["month"] == limit.isoformat()
    with pytest.raises(ValueError, match="days old"):
        macro._parse_shiller_basis(row.format(limit - timedelta(days=1)))


async def test_accepts_basis_from_today():
    today = NOW.date().isoformat()
    assert macro._parse_shiller_basis(HEADER + f"{today},7400,,,,,,,,38\n")["month"] == today


async def test_rejects_basis_from_the_future():
    tomorrow = NOW.date() + timedelta(days=1)
    with pytest.raises(ValueError, match="days old"):
        macro._parse_shiller_basis(HEADER + f"{tomorrow},7400,,,,,,,,38\n")


@pytest.mark.parametrize("pe10,ok", [(2.9, False), (3, True), (100, True), (100.1, False)])
async def test_pe10_must_be_plausible(pe10, ok):
    text = CSV + f"2026-12-15,7500,,,,,,,,{pe10}\n"
    if ok:
        assert macro._parse_shiller_basis(text)["pe10"] == pe10
    else:
        with pytest.raises(ValueError, match="implausible PE10"):
            macro._parse_shiller_basis(text)


@pytest.mark.parametrize("sp500", [74, 740, 74000])
async def test_implausible_price_ratio_uses_the_stored_value(monkeypatch, sp500):
    _use_csv(monkeypatch, HEADER + f"2026-12-01,{sp500},,,,,,,,38\n")
    await _store(39.5, days_ago=3)
    result = await macro._fetch_shiller_pe()
    assert (result["value"], result["is_fallback"]) == (39.5, True)


# Kurs 7770: Verhaeltnis genau 2 bei 3885, genau 0.5 bei 15540.
@pytest.mark.parametrize("sp500,ok", [(3884, False), (3885, True), (15540, True), (15541, False)])
async def test_price_ratio_limits(monkeypatch, sp500, ok):
    _use_csv(monkeypatch, HEADER + f"2026-12-01,{sp500},,,,,,,,38\n")
    await _store(39.5, days_ago=3)
    assert (await macro._fetch_shiller_pe())["is_fallback"] is not ok


async def test_corrected_source_is_used_at_once(monkeypatch):
    """Eine Basis mit falschem S&P-Stand darf nicht im Cache bleiben."""
    await _store(39.5, days_ago=3)
    _use_csv(monkeypatch, HEADER + "2026-12-01,740,,,,,,,,38\n")
    assert (await macro._fetch_shiller_pe())["is_fallback"] is True

    calls = _use_csv(monkeypatch, CSV)
    result = await macro._fetch_shiller_pe()
    assert (result["value"], result["is_fallback"]) == (pytest.approx(38.0 * 7770 / 7400), False)
    assert len(calls) == 1


async def test_missing_price_keeps_the_cached_basis(monkeypatch):
    calls = _use_csv(monkeypatch, CSV)
    _use_price(monkeypatch, None)
    assert await macro._fetch_shiller_pe() is None
    _use_price(monkeypatch, 7770.0)
    assert (await macro._fetch_shiller_pe())["is_fallback"] is False
    assert len(calls) == 1


@pytest.mark.parametrize("broken", ["csv", "price"])
async def test_falls_back_to_last_stored_value(monkeypatch, broken):
    _use_csv(monkeypatch, RuntimeError("down") if broken == "csv" else CSV)
    if broken == "price":
        _use_price(monkeypatch, None)
    await _store(39.5, days_ago=3, raw={"as_of": "2026-12-26"})
    result = await macro._fetch_shiller_pe()
    assert result == {
        "value": 39.5, "as_of": "2026-12-26", "is_fallback": True,
        "updated_at": (NOW - timedelta(days=3)).isoformat(),
    }


async def test_stored_row_without_as_of_uses_fetch_date(monkeypatch):
    _use_csv(monkeypatch, RuntimeError("down"))
    await _store(39.5, days_ago=3)
    assert (await macro._fetch_shiller_pe())["as_of"] == date(2026, 12, 27).isoformat()


@pytest.mark.parametrize("value,days_ago", [(None, 1), (39.5, macro.SHILLER_FALLBACK_MAX_AGE_DAYS + 1)])
async def test_no_fallback_from_empty_or_old_value(monkeypatch, value, days_ago):
    _use_csv(monkeypatch, RuntimeError("down"))
    await _store(value, days_ago=days_ago)
    assert await macro._fetch_shiller_pe() is None


async def test_no_stored_value_and_broken_db(monkeypatch):
    _use_csv(monkeypatch, RuntimeError("down"))
    assert await macro._fetch_shiller_pe() is None

    def _broken():
        raise RuntimeError("db down")

    monkeypatch.setattr(macro, "async_session", _broken)
    assert await macro._fetch_shiller_pe() is None


def _stub_other_sources(monkeypatch) -> None:
    async def _pair(*args, **kwargs):
        return None

    async def _series(*args, **kwargs):
        return []

    monkeypatch.setattr(macro, "_get_fred_api_key", lambda: None)
    monkeypatch.setattr(macro, "_fred_get", _pair)
    monkeypatch.setattr(macro, "_fred_get_series", _series)
    monkeypatch.setattr(price_service, "get_vix", lambda: None)


async def _persist() -> dict:
    cache.delete(macro._MACRO_CACHE_KEY)
    cache.delete(macro._SHILLER_BASIS_CACHE_KEY)
    async with TestSession() as db:
        await macro.persist_indicators_async(db)
    data = await macro.fetch_all_indicators()
    return next(i for i in data["indicators"] if i["name"] == "shiller_pe")


async def test_outage_keeps_the_stored_value_and_its_date(monkeypatch):
    """Vorher ersetzte ein Ausfall den letzten guten Wert durch NULL."""
    _stub_other_sources(monkeypatch)
    _use_csv(monkeypatch, CSV)
    fresh = await _persist()
    assert fresh["value"] == 39.9
    assert (fresh["status"], fresh["is_fallback"], fresh["as_of"]) == ("red", False, "2026-12-29")

    _use_csv(monkeypatch, RuntimeError("down"))
    later = NOW + timedelta(days=5)
    monkeypatch.setattr(macro, "utcnow", lambda: later)
    stale = await _persist()
    assert (stale["value"], stale["status"], stale["is_fallback"], stale["as_of"]) == (39.9, "red", True, "2026-12-29")

    row = await _stored()
    assert float(row.value) == 39.9
    assert row.fetched_at == NOW  # nicht verjuengt, sonst liefe die Frist nie ab

    much_later = NOW + timedelta(days=macro.SHILLER_FALLBACK_MAX_AGE_DAYS + 1)
    monkeypatch.setattr(macro, "utcnow", lambda: much_later)
    gone = await _persist()
    assert (gone["value"], gone["status"]) == (None, "unavailable")
    assert float((await _stored()).value) == 39.9

    _use_csv(monkeypatch, CSV)
    assert (await _persist())["is_fallback"] is False
    assert (await _stored()).fetched_at == much_later
