"""
Tests for the health-check endpoints.
"""
import pytest
from httpx import AsyncClient


@pytest.mark.asyncio
async def test_health_ok(client: AsyncClient):
    response = await client.get("/api/v1/health")
    assert response.status_code == 200
    data = response.json()
    assert data["status"] == "ok"
    assert "PrepPilot" in data["service"]


@pytest.mark.asyncio
async def test_health_config(client: AsyncClient):
    response = await client.get("/api/v1/health/config")
    assert response.status_code == 200
    data = response.json()
    assert "app_env" in data
    assert "ai_mock_mode" in data
    assert "watsonx_configured" in data


@pytest.mark.asyncio
async def test_root(client: AsyncClient):
    response = await client.get("/")
    assert response.status_code == 200
    assert response.json()["version"] == "0.1.0"
