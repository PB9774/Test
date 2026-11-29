import pytest
from fastapi.testclient import TestClient

from app.errors import ProviderFailure, UpstreamTimeout
from app.main import app, orchestrator
from app.orchestrator import ResearchOrchestrator
from app.providers import ConfigurableFakeSearchProvider, FakeReportGenerator

client = TestClient(app)


def test_success():
    r = client.post("/research", json={"topic": "  machine   learning  "})
    assert r.status_code == 200
    data = r.json()
    assert data["status"] == "completed"
    assert data["topic"] == "machine learning"
    assert data["sources"]
    assert "# Research: machine learning" in data["markdown"]


def test_empty_search():
    original = orchestrator.search_provider
    orchestrator.search_provider = ConfigurableFakeSearchProvider(result=[])
    try:
        r = client.post("/research", json={"topic": "no matches"})
        assert r.status_code == 200
        assert r.json() == {
            "status": "completed",
            "topic": "no matches",
            "findings": [],
            "sources": [],
            "markdown": "# Research: no matches\n",
        }
    finally:
        orchestrator.search_provider = original


def test_malformed_input():
    r = client.post("/research", data=b"{not json", headers={"content-type": "application/json"})
    assert r.status_code == 400
    assert r.json()["error"]["code"] == "invalid_json"


def test_unsupported_content_type():
    r = client.post("/research", data='{"topic":"x"}', headers={"content-type": "text/plain"})
    assert r.status_code == 415


def test_provider_failure():
    original = orchestrator.search_provider
    orchestrator.search_provider = ConfigurableFakeSearchProvider(error=ProviderFailure())
    try:
        r = client.post("/research", json={"topic": "provider failure"})
        assert r.status_code == 502
        assert r.json()["error"]["code"] == "provider_error"
    finally:
        orchestrator.search_provider = original


def test_timeout():
    original = orchestrator.search_provider
    orchestrator.search_provider = ConfigurableFakeSearchProvider(error=UpstreamTimeout())
    try:
        r = client.post("/research", json={"topic": "timeout"})
        assert r.status_code == 504
        assert r.json()["error"]["code"] == "upstream_timeout"
    finally:
        orchestrator.search_provider = original


def test_source_3_stays_linked_after_filtering():
    search = ConfigurableFakeSearchProvider(result=[
        type("S", (), {"title":"one", "url":"https://a", "excerpt":"a"})(),
        type("S", (), {"title":"blank", "url":"https://b", "excerpt":"   "})(),
        type("S", (), {"title":"two", "url":"https://c", "excerpt":"c"})(),
        type("S", (), {"title":"three", "url":"https://d", "excerpt":"d"})(),
    ])
    class CiteThree:
        def summarizeFindings(self, topic, excerpts):
            return [{"claim":"Only three", "explanation":"Cites source 3", "sources":[3]}]
    orch = ResearchOrchestrator(search, CiteThree(), FakeReportGenerator())
    result = orch.run("topic")
    assert result["findings"][0]["sourceIds"] == [3]
    assert [s["id"] for s in result["sources"]] == [3]
    assert "[3](<https://d>)" in result["markdown"]
