"""Tests for performance API endpoints."""

from unittest.mock import AsyncMock, patch

import pytest
from httpx import AsyncClient

pytestmark = pytest.mark.asyncio

TEST_PASSWORD = "TestPassw0rd!2026"


async def register_and_login(client: AsyncClient, email="perf@example.com"):
    await client.post("/api/auth/register", json={"email": email, "password": TEST_PASSWORD})
    res = await client.post("/api/auth/login", json={"email": email, "password": TEST_PASSWORD})
    return res.json()["access_token"]


def auth(token: str):
    return {"Authorization": f"Bearer {token}"}


class TestPortfolioHistory:
    async def test_history_unauthorized(self, client):
        res = await client.get("/api/portfolio/history")
        assert res.status_code in (401, 403)

    async def test_history_success(self, client):
        token = await register_and_login(client)
        with patch("api.performance.get_portfolio_history", new_callable=AsyncMock) as mock_hist:
            mock_hist.return_value = {"dates": [], "values": [], "benchmark": []}
            res = await client.get("/api/portfolio/history", headers=auth(token))
            assert res.status_code == 200
            mock_hist.assert_called_once()

    @pytest.mark.parametrize("query, downsample", [("", True), ("?raw=true", False)])
    async def test_history_raw_disables_downsampling(self, client, query, downsample):
        token = await register_and_login(client)
        with patch("api.performance.get_portfolio_history", new_callable=AsyncMock) as mock_hist:
            mock_hist.return_value = {"data": []}
            res = await client.get(f"/api/portfolio/history{query}", headers=auth(token))
        assert res.status_code == 200
        assert mock_hist.call_args.kwargs["downsample"] is downsample

    async def test_history_with_params(self, client):
        token = await register_and_login(client)
        with patch("api.performance.get_portfolio_history", new_callable=AsyncMock) as mock_hist:
            mock_hist.return_value = {"dates": [], "values": []}
            res = await client.get(
                "/api/portfolio/history?start=2025-01-01&end=2025-12-31&benchmark=^SSMI",
                headers=auth(token),
            )
            assert res.status_code == 200


class TestMonthlyReturns:
    async def test_monthly_returns_unauthorized(self, client):
        res = await client.get("/api/portfolio/monthly-returns")
        assert res.status_code in (401, 403)

    async def test_monthly_returns_success(self, client):
        token = await register_and_login(client)
        with patch("services.performance_history_service.get_monthly_returns", new_callable=AsyncMock) as mock_mr:
            mock_mr.return_value = {"years": []}
            res = await client.get("/api/portfolio/monthly-returns", headers=auth(token))
            assert res.status_code == 200


class TestTotalReturn:
    async def test_total_return_unauthorized(self, client):
        res = await client.get("/api/portfolio/total-return")
        assert res.status_code in (401, 403)

    async def test_total_return_success(self, client):
        token = await register_and_login(client)
        with patch("services.total_return_service.get_total_return", new_callable=AsyncMock) as mock_tr:
            mock_tr.return_value = {"total_return_chf": 0, "total_return_pct": 0}
            res = await client.get("/api/portfolio/total-return", headers=auth(token))
            assert res.status_code == 200


class TestRecalculate:
    async def test_recalculate_unauthorized(self, client):
        res = await client.post("/api/portfolio/recalculate")
        assert res.status_code in (401, 403)

    async def test_recalculate_all_success(self, client):
        token = await register_and_login(client)
        # Patch-Ziel = Bindungsstelle: api/performance.py:16 importiert den Namen auf
        # Modul-Ebene, ein Patch auf services.recalculate_service greift dort nicht —
        # der Test lief dann durch die ECHTE Recalculation (nur deshalb harmlos, weil
        # der frische User keine Positionen hat). assert_called_once() haelt das ehrlich.
        with patch("api.performance.recalculate_all_positions", new_callable=AsyncMock) as mock_recalc:
            mock_recalc.return_value = []
            res = await client.post("/api/portfolio/recalculate", headers=auth(token))
            assert res.status_code == 200
            data = res.json()
            assert "recalculated" in data
            assert "positions" in data
            mock_recalc.assert_called_once()


class TestCoreSatelliteAllocation:
    async def test_allocation_unauthorized(self, client):
        res = await client.get("/api/portfolio/allocation/core-satellite")
        assert res.status_code in (401, 403)

    async def test_allocation_empty(self, client):
        token = await register_and_login(client)
        # Patch-Ziel = Bindungsstelle: services/allocation_service.py:21 importiert
        # get_fx_rates_batch auf Modul-Ebene. Ein Patch auf services.utils wirkte nur,
        # wenn allocation_service zufaellig erst INNERHALB des with-Blocks importiert
        # wurde — im Suite-Lauf ist es laengst geladen, also lief die echte Funktion
        # samt yfinance-Download von 5 FX-Paaren. Same pattern wie
        # test_history_service_pence.py:85.
        with patch("services.allocation_service.get_fx_rates_batch", return_value={"USD": 0.88}) as mock_fx:
            res = await client.get("/api/portfolio/allocation/core-satellite", headers=auth(token))
            assert res.status_code == 200
            data = res.json()
            assert "core" in data
            assert "satellite" in data
            assert "unassigned" in data
            assert data["core"]["value_chf"] == 0
            assert data["satellite"]["value_chf"] == 0
            mock_fx.assert_called_once()  # beweist: kein echter FX-Download


class TestDailyChange:
    async def test_daily_change_unauthorized(self, client):
        res = await client.get("/api/portfolio/daily-change")
        assert res.status_code in (401, 403)

    async def test_daily_change_success(self, client):
        token = await register_and_login(client)
        with patch("services.performance_service.calculate_daily_change", new_callable=AsyncMock) as mock_dc:
            mock_dc.return_value = {"change_chf": 0, "change_pct": 0}
            res = await client.get("/api/portfolio/daily-change", headers=auth(token))
            assert res.status_code == 200
