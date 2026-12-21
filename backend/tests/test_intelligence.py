from fastapi.testclient import TestClient
from app.main import app
from app import intelligence


def test_research_workflow(monkeypatch):
    async def provider(url, key, payload):
        if "tavily" in url:
            return {"results": [{"title": "Example", "url": "https://example.com"}]}
        if "firecrawl" in url:
            return {"success": True, "data": {"markdown": "Example provides booking services."}}
        report = {
            "summary": "Booking services", "industry": "Services",
            "business_model": "Booking", "digital_maturity": "Unknown",
            "findings": [{"observation": "Booking services", "evidence": "booking services",
                          "source_url": "https://example.com/", "kind": "observed"}],
            "opportunities": [],
            "scoring": {"technology": 10, "growth": 10, "maturity": 10,
                        "relevance": 10, "contact": 5, "explanation": "Limited evidence"}
        }
        import json
        return {"choices": [{"message": {"content": json.dumps(report)}}]}
    monkeypatch.setattr(intelligence, "provider_post", provider)
    with TestClient(app) as client:
        lead_id = client.post("/leads", json={"company": "Research workflow"}).json()["id"]
        assert client.post(f"/leads/{lead_id}/analyse").status_code == 409
        assert client.post(f"/leads/{lead_id}/website-candidates").json()["candidates"]
        assert client.put(f"/leads/{lead_id}/website", json={"website": "https://example.com"}).status_code == 200
        assert client.post(f"/leads/{lead_id}/crawl").status_code == 200
        report = client.post(f"/leads/{lead_id}/analyse").json()["report"]
        assert report["total"] == 45
        assert report["category"] == "Low priority"
        assert client.get(f"/leads/{lead_id}/intelligence").json()["report"]["total"] == 45
        assert "Research workflow" in client.get("/leads-export").text


def test_score_boundaries():
    assert [intelligence.score_category(n) for n in (39, 40, 60, 80)] == [
        "Research required", "Low priority", "Medium priority", "High priority"]
