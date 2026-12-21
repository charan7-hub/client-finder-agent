import asyncio
from datetime import datetime, timedelta, timezone
from typing import Literal

from fastapi import APIRouter, HTTPException
from pydantic import BaseModel, Field
from sqlalchemy import DateTime, Integer, JSON, String, Text, select
from sqlalchemy.orm import mapped_column

from .main import Base, Session, now, record

router = APIRouter()


class Job(Base):
    __tablename__ = "jobs"
    id = mapped_column(Integer, primary_key=True)
    kind = mapped_column(String(30), nullable=False)
    payload = mapped_column(JSON, nullable=False)
    status = mapped_column(String(20), nullable=False, default="Pending", index=True)
    active_key = mapped_column(String(200), unique=True, nullable=True)
    attempts = mapped_column(Integer, default=0)
    available_at = mapped_column(DateTime(timezone=True), default=now)
    lease_until = mapped_column(DateTime(timezone=True), nullable=True)
    result = mapped_column(JSON, nullable=True)
    error = mapped_column(Text, default="")
    created_at = mapped_column(DateTime(timezone=True), default=now)


class Schedule(Base):
    __tablename__ = "job_schedules"
    id = mapped_column(Integer, primary_key=True)
    kind = mapped_column(String(30), nullable=False)
    payload = mapped_column(JSON, nullable=False)
    interval_minutes = mapped_column(Integer, nullable=False)
    next_run = mapped_column(DateTime(timezone=True), nullable=False)
    enabled = mapped_column(Integer, default=1)


class JobInput(BaseModel):
    kind: Literal["discovery", "crawl", "analyse"]
    payload: dict


class ScheduleInput(JobInput):
    interval_minutes: int = Field(ge=60, le=525600)


def validate_payload(kind, payload):
    from .main import DiscoveryInput
    if kind == "discovery":
        return DiscoveryInput.model_validate(payload).model_dump()
    lead_id = payload.get("lead_id")
    if not isinstance(lead_id, int) or lead_id < 1:
        raise ValueError("A positive lead_id is required")
    return {"lead_id": lead_id}


def job_key(kind, payload):
    import json
    import hashlib
    digest = hashlib.sha256(json.dumps(payload, sort_keys=True).encode()).hexdigest()
    return kind + ":" + digest


@router.post("/jobs", status_code=201)
async def enqueue(data: JobInput):
    try:
        payload = validate_payload(data.kind, data.payload)
    except ValueError:
        raise HTTPException(422, "Invalid job payload")
    from sqlalchemy.exc import IntegrityError
    async with Session() as session:
        job = Job(kind=data.kind, payload=payload, active_key=job_key(data.kind, payload))
        session.add(job)
        try:
            await session.commit()
        except IntegrityError:
            await session.rollback()
            raise HTTPException(409, "An identical job is already active")
        return record(job)


@router.get("/jobs")
async def list_jobs():
    async with Session() as session:
        return [record(j) for j in (await session.scalars(select(Job).order_by(Job.id.desc()).limit(100))).all()]


@router.put("/jobs/{job_id}/cancel")
async def cancel_job(job_id: int):
    async with Session() as session:
        job = await session.get(Job, job_id, with_for_update=True)
        if not job:
            raise HTTPException(404, "Job not found")
        if job.status not in ("Pending", "Running"):
            raise HTTPException(409, "Job cannot be cancelled in its current state")
        if job.status == "Pending":
            job.status, job.active_key = "Cancelled", None
        else:
            job.status = "Cancelling"
        await session.commit()
        return record(job)


@router.post("/schedules", status_code=201)
async def create_schedule(data: ScheduleInput):
    try:
        payload = validate_payload(data.kind, data.payload)
    except ValueError:
        raise HTTPException(422, "Invalid schedule payload")
    async with Session() as session:
        schedule = Schedule(kind=data.kind, payload=payload, interval_minutes=data.interval_minutes,
                            next_run=now() + timedelta(minutes=data.interval_minutes))
        session.add(schedule)
        await session.commit()
        return record(schedule)


@router.get("/schedules")
async def list_schedules():
    async with Session() as session:
        return [record(s) for s in (await session.scalars(select(Schedule))).all()]


@router.put("/schedules/{schedule_id}/{state}")
async def set_schedule(schedule_id: int, state: Literal["pause", "resume"]):
    async with Session() as session:
        schedule = await session.get(Schedule, schedule_id)
        if not schedule:
            raise HTTPException(404, "Schedule not found")
        schedule.enabled = int(state == "resume")
        if schedule.enabled:
            schedule.next_run = now() + timedelta(minutes=schedule.interval_minutes)
        await session.commit()
        return record(schedule)


async def tick_schedules():
    from sqlalchemy.exc import IntegrityError
    async with Session() as session:
        schedules = (await session.scalars(select(Schedule).where(
            Schedule.enabled == 1, Schedule.next_run <= now()).with_for_update(skip_locked=True))).all()
        for schedule in schedules:
            try:
                async with session.begin_nested():
                    session.add(Job(kind=schedule.kind, payload=schedule.payload,
                                    active_key=job_key(schedule.kind, schedule.payload)))
                    await session.flush()
            except IntegrityError:
                pass
            schedule.next_run = now() + timedelta(minutes=schedule.interval_minutes)
        await session.commit()


async def claim_job():
    async with Session() as session:
        expired = (await session.scalars(select(Job).where(
            Job.status.in_(["Running", "Cancelling"]), Job.lease_until < now()).with_for_update(skip_locked=True))).all()
        for job in expired:
            job.status = ("Cancelled" if job.status == "Cancelling" else
                          "Pending" if job.attempts < 3 else "Failed")
            if job.status in ("Failed", "Cancelled"):
                job.active_key = None
            else:
                job.available_at = now()
            job.error = "Previous worker lease expired"
        await session.flush()
        job = await session.scalar(select(Job).where(Job.status == "Pending", Job.available_at <= now())
                                   .order_by(Job.id).with_for_update(skip_locked=True).limit(1))
        if not job:
            await session.commit()
            return None
        job.status = "Running"
        job.attempts += 1
        job.lease_until = now() + timedelta(minutes=5)
        await session.commit()
        return record(job)


async def execute_job(job):
    from .main import discover, DiscoveryInput
    from .intelligence import crawl, analyse
    if job["kind"] == "discovery":
        return await discover(DiscoveryInput.model_validate(job["payload"]))
    if job["kind"] == "crawl":
        return await crawl(job["payload"]["lead_id"])
    return await analyse(job["payload"]["lead_id"])


async def run_once():
    from fastapi import HTTPException
    await tick_schedules()
    job = await claim_job()
    if not job:
        return False
    result, error, retry, cancelled = None, "", False, False
    task = asyncio.create_task(execute_job(job))
    try:
        deadline = asyncio.get_running_loop().time() + 240
        while not task.done():
            await asyncio.wait({task}, timeout=2)
            if task.done():
                break
            async with Session() as session:
                current = await session.get(Job, job["id"])
                if current.status == "Cancelling":
                    cancelled = True
                    break
            if asyncio.get_running_loop().time() >= deadline:
                raise TimeoutError()
        if cancelled:
            task.cancel()
            await asyncio.gather(task, return_exceptions=True)
        else:
            result = await task
        # Store a compact result rather than page content.
        if result and "markdown" in result:
            result = {"lead_id": result["lead_id"], "completed": True}
        from fastapi.encoders import jsonable_encoder
        result = jsonable_encoder(result)
    except HTTPException as exc:
        error, retry = str(exc.detail), exc.status_code >= 500
    except Exception:
        error, retry = "Job execution failed", True
    finally:
        if not task.done():
            task.cancel()
            await asyncio.gather(task, return_exceptions=True)
    async with Session() as session:
        current = await session.get(Job, job["id"], with_for_update=True)
        if current.status == "Cancelling" and current.attempts == job["attempts"]:
            cancelled = True
        elif current.status != "Running" or current.attempts != job["attempts"]:
            return True
        current.error, current.result = error, result
        current.lease_until = None
        if cancelled:
            current.status, current.active_key = "Cancelled", None
        elif error and retry and current.attempts < 3:
            current.status = "Pending"
            current.available_at = now() + timedelta(seconds=30 * current.attempts)
        else:
            current.status = "Failed" if error else "Completed"
            current.active_key = None
        await session.commit()
    return True
