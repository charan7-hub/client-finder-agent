import asyncio
from fastapi.testclient import TestClient
from app.main import app
from app import jobs


def test_queue_and_schedule(monkeypatch):
    async def execute(job):
        return {"created": 2, "existing": 0}
    monkeypatch.setattr(jobs, "execute_job", execute)
    payload = {"latitude": 12, "longitude": 77, "categories": ["Hotels"]}
    with TestClient(app) as client:
        job = client.post("/jobs", json={"kind": "discovery", "payload": payload}).json()
        assert job["status"] == "Pending"
        assert client.post("/jobs", json={"kind": "discovery", "payload": payload}).status_code == 409
        assert asyncio.run(jobs.run_once())
        completed = next(j for j in client.get("/jobs").json() if j["id"] == job["id"])
        assert completed["status"] == "Completed"
        assert completed["result"]["created"] == 2
        scheduled = client.post("/schedules", json={
            "kind": "discovery", "payload": payload, "interval_minutes": 1440}).json()
        assert client.put(f"/schedules/{scheduled['id']}/pause").json()["enabled"] == 0
        assert client.put(f"/schedules/{scheduled['id']}/resume").json()["enabled"] == 1


def test_cancel_pending_job():
    with TestClient(app) as client:
        job = client.post("/jobs", json={"kind": "crawl", "payload": {"lead_id": 9876}}).json()
        assert client.put(f"/jobs/{job['id']}/cancel").json()["status"] == "Cancelled"


def test_retry_and_expired_lease(monkeypatch):
    from datetime import timedelta
    from fastapi import HTTPException
    from app.main import Session, now

    async def fail(job):
        raise HTTPException(502, "Provider unavailable")

    async def expire(job_id):
        async with Session() as session:
            job = await session.get(jobs.Job, job_id)
            job.status = "Running"
            job.lease_until = now() - timedelta(minutes=1)
            await session.commit()

    monkeypatch.setattr(jobs, "execute_job", fail)
    with TestClient(app) as client:
        job = client.post("/jobs", json={"kind": "analyse", "payload": {"lead_id": 12345}}).json()
        assert asyncio.run(jobs.run_once())
        row = next(j for j in client.get("/jobs").json() if j["id"] == job["id"])
        assert row["status"] == "Pending" and row["attempts"] == 1
        asyncio.run(expire(job["id"]))
        recovered = asyncio.run(jobs.claim_job())
        assert recovered["id"] == job["id"] and recovered["attempts"] == 2
