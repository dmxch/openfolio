"""Yahoo kennt für Futures (GC=F, SI=F) den Zeitraum «5d» nicht mehr.

Der Fake verhält sich wie Yahoo seit dem 31.12.2026: Ein Future mit
``period="5d"`` ergibt einen leeren Frame, ein Startdatum liefert Kurse.
Netzfrei: yf.download und yf.Ticker sind ersetzt.
"""
from __future__ import annotations

from datetime import date, timedelta

import pandas as pd
import pytest

import yf_patch
from services import cache_service, price_service

START = (date.today() - timedelta(days=7)).isoformat()
PRICES = {"GC=F": [3533.6, 3596.7], "SI=F": [40.27, 42.44], "SPY": [700.0, 707.0]}


def _frame(symbols, kwargs):
    index = pd.DatetimeIndex(["2026-12-30", "2026-12-31"])
    data = {}
    for symbol in symbols:
        empty = symbol.endswith("=F") and kwargs.get("period") == "5d"
        key = (symbol, "Close") if kwargs.get("group_by") == "ticker" else ("Close", symbol)
        data[key] = [float("nan")] * 2 if empty else PRICES[symbol]
    return pd.DataFrame(data, index=index)


@pytest.fixture
def yahoo(monkeypatch):
    calls: list[tuple[list[str], dict]] = []

    def download(symbols, **kwargs):
        calls.append((symbols, kwargs))
        return _frame(symbols, kwargs)

    monkeypatch.setattr(yf_patch.yf, "download", download)
    return calls


def test_refresh_batch_prices_futures_next_to_stocks(yahoo, monkeypatch):
    monkeypatch.setattr(cache_service, "_divisor_and_currency", lambda ticker: (1.0, "USD"))
    result = cache_service._download_yahoo_batch(["SPY", "GC=F", "SI=F"])
    assert {t: r["price"] for t, r in result.items()} == {"SPY": 707.0, "GC=F": 3596.7, "SI=F": 42.44}
    assert result["SPY"]["change_pct"] == 1.0
    assert result["GC=F"]["change_pct"] == 1.79


def test_only_futures_get_a_start_date(yahoo):
    yf_patch.yf_download(["SPY", "GC=F"], period="5d", group_by="ticker")
    (stocks, stock_kwargs), (futures, future_kwargs) = yahoo
    assert stocks == ["SPY"] and stock_kwargs["period"] == "5d" and "start" not in stock_kwargs
    assert futures == ["GC=F"] and future_kwargs["start"] == START and "period" not in future_kwargs


@pytest.mark.parametrize("group_by", ["ticker", "column"])
def test_single_future(yahoo, group_by):
    frame = yf_patch.yf_download("GC=F", period="5d", group_by=group_by)
    key = ("GC=F", "Close") if group_by == "ticker" else ("Close", "GC=F")
    assert frame[key].tolist() == PRICES["GC=F"]


@pytest.mark.parametrize("symbols,period", [(["SPY", "GC=F"], "2y"), (["SPY"], "5d")])
def test_other_requests_stay_one_call(yahoo, symbols, period):
    yf_patch.yf_download(symbols, period=period)
    assert len(yahoo) == 1
    assert yahoo[0][0] == symbols and yahoo[0][1]["period"] == period


@pytest.mark.parametrize(
    "ticker,expected", [("GC=F", {"start": START}), ("SPY", {"period": "5d"})]
)
def test_history_strict_uses_the_same_window(monkeypatch, ticker, expected):
    seen = {}

    class Ticker:
        def __init__(self, symbol):
            pass

        def history(self, **kwargs):
            seen.update(kwargs)
            return pd.DataFrame({"Close": [1.0]})

    monkeypatch.setattr(yf_patch.yf, "Ticker", Ticker)
    yf_patch.yf_history_strict(ticker, "5d")
    assert {k: v for k, v in seen.items() if k in ("period", "start")} == expected


# --- Tagesänderung: previous_close fehlt bei Futures ---------------------------


def _live_price(monkeypatch, ticker, quote):
    """get_stock_price ohne Cache und Datenbank; fehlende Felder sind None wie bei yfinance."""
    monkeypatch.setattr(price_service.cache, "get", lambda key: None)
    monkeypatch.setattr(price_service.cache, "set", lambda *args, **kwargs: None)
    monkeypatch.setattr(cache_service, "get_cached_price_sync", lambda *args, **kwargs: None)
    monkeypatch.setattr(price_service, "yf_fast_info", lambda t, fields: {f: quote.get(f) for f in fields})
    return price_service.get_stock_price(ticker)


def test_future_change_uses_the_daily_previous_close(monkeypatch):
    quote = {"last_price": 80.87, "regular_market_previous_close": 76.36, "currency": "USD"}
    assert _live_price(monkeypatch, "CL=F", quote) == {"price": 80.87, "currency": "USD", "change_pct": 5.91}


def test_stock_change_keeps_previous_close(monkeypatch):
    quote = {"last_price": 110.0, "previous_close": 100.0, "regular_market_previous_close": 50.0, "currency": "USD"}
    assert _live_price(monkeypatch, "SPY", quote)["change_pct"] == 10.0


@pytest.mark.parametrize("previous", [None, 0, float("nan")])
def test_missing_previous_close_is_no_change_not_zero(monkeypatch, previous):
    quote = {"last_price": 80.87, "regular_market_previous_close": previous, "currency": "USD"}
    assert _live_price(monkeypatch, "CL=F", quote)["change_pct"] is None
