import httpx
from fastapi.testclient import TestClient
from app.main import app
from app import geography


def test_postal_lookup(monkeypatch):
    client_type = httpx.AsyncClient
    calls = []
    def handler(request):
        calls.append(request)
        return httpx.Response(200, json=[{
            "display_name": "Bengaluru, India", "lat": "12.9797", "lon": "77.5947"}])
    def factory(**kwargs):
        return client_type(transport=httpx.MockTransport(handler), **kwargs)
    geography._cache.clear()
    monkeypatch.setattr(geography.httpx, "AsyncClient", factory)
    with TestClient(app) as client:
        for _ in range(2):
            response = client.get("/geography/postal", params={"postal_code": "560001", "country": "IN"})
            assert response.status_code == 200
            assert response.json()[0]["latitude"] == 12.9797
        assert len(calls) == 1
        assert client.get("/geography/postal", params={"postal_code": "!", "country": "IN"}).status_code == 422
