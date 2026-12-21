import os
os.environ["DATABASE_URL"] = "sqlite+aiosqlite:///./test_taurus.db"
from fastapi.testclient import TestClient
from app.main import app

def test_local_workflow():
    with TestClient(app) as client:
        lead = client.post("/leads", json={"company":"Example Co"}).json()
        assert lead["id"]
        lid = lead["id"]
        assert client.post(f"/leads/{lid}/notes", json={"body":"Call next week"}).status_code == 201
        assert client.get(f"/leads/{lid}/notes").json()[0]["body"] == "Call next week"
        assert client.post("/discovery/run", json={"latitude":0,"longitude":0,"categories":["Unknown"]}).status_code == 422
        assert client.put(f"/leads/{lid}/research", json={"summary":"Manual notes"}).status_code == 200
        draft = client.post("/drafts", json={"lead_id":lid,"subject":"Introduction","body":"Hello"}).json()
        assert client.put(f"/drafts/{draft['id']}/approve").json()["status"] == "Approved"
        assert client.put(f"/drafts/{draft['id']}/approve").status_code == 409
        assert client.get("/overview").json()["approved"] >= 1
        assert client.put(f"/leads/{lid}", json={"company":"Example Co","status":"Qualified"}).json()["status"] == "Qualified"
        followup = client.post("/followups", json={"lead_id":lid,"due_at":"2030-01-01T10:00:00Z"}).json()
        assert client.put(f"/followups/{followup['id']}/cancel").json()["status"] == "Cancelled"
        assert any(item["lead_id"] == lid for item in client.get("/research").json())
        assert any(item["id"] == lid for item in client.get("/leads").json())

def test_discovery_import_and_repeat(monkeypatch):
    import httpx
    from app import main
    payload = {"elements":[{"type":"node","id":987654321,"lat":12.0,"lon":77.0,
                            "tags":{"name":"Workflow Test Restaurant","amenity":"restaurant"}}]}
    original_client = httpx.AsyncClient
    def client_factory(**kwargs):
        return original_client(transport=httpx.MockTransport(
            lambda request: httpx.Response(200, json=payload)), **kwargs)
    monkeypatch.setattr(main.httpx, "AsyncClient", client_factory)
    with TestClient(app) as client:
        body = {"latitude":12,"longitude":77,"categories":["Restaurants"]}
        first = client.post("/discovery/run", json=body)
        assert first.status_code == 200
        assert first.json()["created"] + first.json()["existing"] == 1
        second = client.post("/discovery/run", json=body)
        assert second.json() == {"created":0,"existing":1}

