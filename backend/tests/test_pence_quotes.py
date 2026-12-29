"""Pence-Kurse stehen überall in Pfund, auf jedem Weg und an jedem britischen Handelsplatz.

Auslöser: «Testen» legte 2800 GBp ungeteilt unter price:<Ticker> ab, den sich alle
Nutzer teilen. Und der laufende Abruf teilte nur Ticker mit der Endung .L.
"""
from datetime import date, timedelta

import pandas as pd
import pytest
from sqlalchemy import select

from constants.currencies import is_pence, may_quote_in_pence
from models.price_cache import PriceCache
from services import cache, price_service
from services import cache_service as cs

TICKERS = ["SHEL.L", "SHELL.XC", "SHEP.AQ", "FUND.XC", "AAPL"]


@pytest.fixture(autouse=True)
def _clean_cache():
    keys = [f"{prefix}:{t}" for t in TICKERS for prefix in ("price", "quote_currency")]
    for key in keys:
        cache.delete(key)
    yield
    for key in keys:
        cache.delete(key)


@pytest.fixture
def no_db_price(monkeypatch):
    monkeypatch.setattr(cs, "get_cached_price_sync", lambda *a, **kw: None)


def _fast_info(monkeypatch, currency, last=2800.0, previous=2744.0):
    monkeypatch.setattr(price_service, "yf_fast_info", lambda t, fields: {
        "last_price": last, "previous_close": previous, "currency": currency,
    })


def _frame(closes: dict[str, list[float]]) -> pd.DataFrame:
    index = pd.date_range(date.today() - timedelta(days=1), periods=2)
    return pd.DataFrame({(t, "Close"): v for t, v in closes.items()}, index=index)


@pytest.mark.parametrize("currency", ["GBp", "GBX"])
@pytest.mark.parametrize("ticker", ["SHEL.L", "SHELL.XC", "SHEP.AQ"])
def test_live_price_is_cached_in_pounds(monkeypatch, no_db_price, ticker, currency):
    _fast_info(monkeypatch, currency)

    result = price_service.get_stock_price(ticker)

    assert (result["price"], result["currency"]) == (28.0, "GBP")
    assert result["change_pct"] == 2.04  # Verhältnis, unabhängig von der Einheit
    assert cache.get(f"price:{ticker}") == result


@pytest.mark.parametrize("ticker,currency", [("FUND.XC", "GBP"), ("SHEL.L", "USD"), ("AAPL", "USD")])
def test_other_currencies_are_not_divided(monkeypatch, no_db_price, ticker, currency):
    _fast_info(monkeypatch, currency)

    result = price_service.get_stock_price(ticker)

    assert (result["price"], result["currency"]) == (2800.0, currency)


def test_unknown_currency_on_a_british_venue_caches_nothing(monkeypatch, no_db_price):
    _fast_info(monkeypatch, None)

    assert price_service.get_stock_price("SHELL.XC") is None
    assert cache.get("price:SHELL.XC") is None
    # Gegenprobe: Ausserhalb gibt es keine Pence, der bisherige Rückfall bleibt.
    assert price_service.get_stock_price("AAPL")["currency"] == "USD"


def test_refresh_divides_by_quote_currency_not_by_suffix(monkeypatch):
    monkeypatch.setattr(cs, "yf_download", lambda tickers, **kw: _frame(
        {"SHELL.XC": [3800.0, 3836.5], "SHEP.AQ": [440.0, 444.0], "FUND.XC": [56.0, 56.3]}
    ))
    quotes = {"SHELL.XC": "GBp", "SHEP.AQ": "GBp", "FUND.XC": "GBP"}
    monkeypatch.setattr(cs, "yf_quote_currency", quotes.__getitem__)

    results = cs._download_yahoo_batch(list(quotes))

    assert {t: (r["price"], r["currency"]) for t, r in results.items()} == {
        "SHELL.XC": (38.365, "GBP"), "SHEP.AQ": (4.44, "GBP"), "FUND.XC": (56.3, "GBP"),
    }


async def test_refresh_converts_old_pence_rows_once(db, monkeypatch):
    """Alte Zeilen standen in Pence unter USD. Ohne Umrechnung zeigte der erste
    Lauf eine Tagesänderung von -99 %."""
    today = date.today()

    def row(ticker, close, currency="USD", source="yahoo"):
        return PriceCache(ticker=ticker, date=today - timedelta(days=1), close=close, currency=currency, source=source)

    # AAPL und FUND.XC (Pfund, früher falsch als USD geführt) bleiben unverändert.
    db.add_all([row("SHELL.XC", 3800), row("FUND.XC", 56), row("AAPL", 190), row("SHEL.L", 28)])
    await db.commit()
    quotes = {"SHELL.XC": "GBp", "FUND.XC": "GBP", "SHEL.L": "GBp"}
    monkeypatch.setattr(cs, "yf_quote_currency", quotes.__getitem__)
    monkeypatch.setattr(cs, "yf_download", lambda tickers, **kw: _frame(
        {"SHELL.XC": [3800.0, 3836.5], "FUND.XC": [56.0, 56.3], "SHEL.L": [2800.0, 2810.0], "AAPL": [190.0, 191.0]}
    ))

    for _ in range(2):
        await cs._store_yahoo_block(db, cs._download_yahoo_batch([*quotes, "AAPL"]), today, set())

    rows = (await db.execute(
        select(PriceCache.ticker, PriceCache.close, PriceCache.currency)
        .where(PriceCache.date == today - timedelta(days=1))
    )).all()
    assert {t: (float(c), cur) for t, c, cur in rows} == {
        "SHELL.XC": (38.0, "GBP"), "FUND.XC": (56.0, "USD"), "AAPL": (190.0, "USD"), "SHEL.L": (28.0, "USD"),
    }


async def test_backfill_converts_old_rows_before_adding_history(db, monkeypatch):
    yesterday = date.today() - timedelta(days=1)
    db.add(PriceCache(ticker="SHELL.XC", date=yesterday, close=3800, currency="USD", source="yahoo"))
    await db.commit()
    monkeypatch.setattr(cs, "yf_quote_currency", lambda t: "GBp")
    monkeypatch.setattr(cs, "yf_download", lambda tickers, **kw: pd.DataFrame(
        {"Close": [3800.0, 3836.5]}, index=pd.date_range(yesterday, periods=2)
    ))

    await cs.backfill_price_history(db, "SHELL.XC")

    rows = (await db.execute(select(PriceCache.close, PriceCache.currency).order_by(PriceCache.date))).all()
    assert [(float(c), cur) for c, cur in rows] == [(38.0, "GBP"), (38.365, "GBP")]


def test_suffix_and_code_helpers():
    assert all(map(may_quote_in_pence, ["SHEL.L", "SMSN.IL", "SHELL.XC", "SHEP.AQ"]))
    assert not any(map(may_quote_in_pence, ["AAPL", "NESN.SW", "SHELL.AS", "L"]))
    assert is_pence("GBp") and is_pence("GBX")
    assert not any(map(is_pence, ["GBP", "USD", "", None]))
