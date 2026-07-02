"""
API smoke tests — deploy gate.

Fast, deterministic tests using FastAPI TestClient.
These hit the actual app but mock no external services,
so they require yfinance connectivity.

Run with: pytest tests/test_api.py -v
"""

import pytest
from fastapi.testclient import TestClient

from app.main import app

client = TestClient(app)


class TestHealthCheck:
    """Health endpoint must always respond."""

    def test_health_returns_200(self):
        response = client.get("/api/health")
        assert response.status_code == 200

    def test_health_has_correct_fields(self):
        response = client.get("/api/health")
        data = response.json()
        assert data["status"] == "healthy"
        assert "version" in data
        assert "app" in data


class TestTickerSearch:
    """Search endpoint must respond with a list."""

    def test_search_returns_results(self):
        response = client.get("/api/data/search", params={"q": "AAPL"})
        assert response.status_code == 200
        data = response.json()
        assert "results" in data
        assert "count" in data
        assert isinstance(data["results"], list)

    def test_search_requires_query(self):
        response = client.get("/api/data/search")
        assert response.status_code == 422  # Validation error


class TestFeatureMetadata:
    """Feature metadata is a static endpoint — always fast."""

    def test_metadata_returns_features(self):
        response = client.get("/api/features/metadata")
        assert response.status_code == 200
        data = response.json()
        assert "features" in data
        assert "total" in data
        assert data["total"] > 0


class TestStrategyTemplates:
    """Strategy templates are static — always fast."""

    def test_templates_returns_list(self):
        response = client.get("/api/research/templates")
        assert response.status_code == 200
        data = response.json()
        assert "templates" in data
        assert isinstance(data["templates"], list)
        assert len(data["templates"]) >= 3  # ma_crossover, momentum, mean_reversion

    def test_each_template_has_presets(self):
        response = client.get("/api/research/templates")
        data = response.json()
        for template in data["templates"]:
            assert "id" in template
            assert "name" in template
            assert "presets" in template
            assert len(template["presets"]) > 0
