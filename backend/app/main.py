import os
import httpx
from .config import get_settings
from datetime import datetime, timezone
from contextlib import asynccontextmanager
from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel, Field
from sqlalchemy import String, Text, Integer, Float, DateTime, ForeignKey, select, func, text
from sqlalchemy.ext.asyncio import create_async_engine, async_sessionmaker
from sqlalchemy.orm import DeclarativeBase, mapped_column

def now():
    return datetime.now(timezone.utc)

class Base(DeclarativeBase):
    pass

class Lead(Base):
    __tablename__ = "leads"
    id = mapped_column(Integer, primary_key=True)
    company = mapped_column(String(200), nullable=False)
    contact = mapped_column(String(200), default="")
    email = mapped_column(String(320), unique=True, nullable=True)
    industry = mapped_column(String(100), default="")
    status = mapped_column(String(40), default="New")
    source = mapped_column(String(100), default="Manual")
    created_at = mapped_column(DateTime(timezone=True), default=now)

class Research(Base):
    __tablename__ = "research"
    id = mapped_column(Integer, primary_key=True)
    lead_id = mapped_column(ForeignKey("leads.id"), unique=True)
    summary = mapped_column(Text, default="")
    evidence_url = mapped_column(Text, default="")
    evidence_excerpt = mapped_column(Text, default="")
    unknowns = mapped_column(Text, default="")
    created_at = mapped_column(DateTime(timezone=True), default=now)

class Draft(Base):
    __tablename__ = "drafts"
    id = mapped_column(Integer, primary_key=True)
    lead_id = mapped_column(ForeignKey("leads.id"))
    subject = mapped_column(String(300))
    body = mapped_column(Text)
    status = mapped_column(String(30), default="Pending")
    created_at = mapped_column(DateTime(timezone=True), default=now)

class Followup(Base):
    __tablename__ = "followups"
    id = mapped_column(Integer, primary_key=True)
    lead_id = mapped_column(ForeignKey("leads.id"))
    due_at = mapped_column(DateTime(timezone=True))
    status = mapped_column(String(30), default="Scheduled")

class Activity(Base):
    __tablename__ = "activities"
    id = mapped_column(Integer, primary_key=True)
    lead_id = mapped_column(ForeignKey("leads.id"))
    action = mapped_column(String(100))
    created_at = mapped_column(DateTime(timezone=True), default=now)

class LeadNote(Base):
    __tablename__ = "lead_notes"
    id = mapped_column(Integer, primary_key=True)
    lead_id = mapped_column(ForeignKey("leads.id"), nullable=False, index=True)
    body = mapped_column(Text, nullable=False)
    created_at = mapped_column(DateTime(timezone=True), default=now)

class BusinessSource(Base):
    __tablename__ = "business_sources"
    id = mapped_column(Integer, primary_key=True)
    lead_id = mapped_column(ForeignKey("leads.id"), nullable=False, index=True)
    source_key = mapped_column(String(120), unique=True, nullable=False)
    latitude = mapped_column(Float, nullable=True)
    longitude = mapped_column(Float, nullable=True)
    address = mapped_column(Text, default="")
    website = mapped_column(Text, default="")
    source_url = mapped_column(Text, default="")

settings = get_settings()
engine = create_async_engine(settings.effective_database_url, pool_pre_ping=True)
Session = async_sessionmaker(engine, expire_on_commit=False)

@asynccontextmanager
async def lifespan(app):
    async with engine.begin() as connection:
        await connection.execute(text("SELECT 1"))
        if settings.app_env != "production" and settings.effective_database_url.startswith("sqlite"):
            await connection.run_sync(Base.metadata.create_all)
    yield
    await engine.dispose()

app = FastAPI(title="Taurus Client Intelligence", lifespan=lifespan)
app.add_middleware(CORSMiddleware, allow_origins=[settings.frontend_url], allow_methods=["GET","POST","PUT"], allow_headers=["Content-Type"])

class LeadInput(BaseModel):
    company: str = Field(min_length=1, max_length=200)
    contact: str = Field(default="", max_length=200)
    email: str | None = Field(default=None, max_length=320)
    industry: str = Field(default="", max_length=100)
    status: str = "New"
    source: str = Field(default="Manual", max_length=100)

class ResearchInput(BaseModel):
    summary: str = ""
    evidence_url: str = ""
    evidence_excerpt: str = ""
    unknowns: str = ""

class DraftInput(BaseModel):
    lead_id: int
    subject: str = Field(min_length=1, max_length=300)
    body: str = Field(min_length=1)

def record(obj):
    return {c.key: getattr(obj, c.key) for c in obj.__table__.columns}

async def require_lead(session, lead_id):
    lead = await session.get(Lead, lead_id)
    if not lead:
        raise HTTPException(404, "Lead not found")
    return lead

class NoteInput(BaseModel):
    body: str = Field(min_length=1, max_length=10000)

DISCOVERY_TAGS = {
    "Restaurants": ('amenity', 'restaurant'),
    "Hotels": ('tourism', 'hotel'),
    "Schools": ('amenity', 'school'),
    "Colleges": ('amenity', 'college'),
    "Hospitals": ('amenity', 'hospital'),
    "Retail shops": ('shop', '*'),
    "Real estate": ('office', 'estate_agent'),
    "IT companies": ('office', 'it'),
    "Manufacturing": ('industrial', '*'),
    "Service businesses": ('craft', '*'),
}

class DiscoveryInput(BaseModel):
    latitude: float = Field(ge=-90, le=90)
    longitude: float = Field(ge=-180, le=180)
    radius_m: int = Field(default=3000, ge=100, le=50000)
    categories: list[str] = Field(min_length=1, max_length=10)
    limit: int = Field(default=50, ge=1, le=500)

class OSMElement(BaseModel):
    type: str
    id: int
    lat: float | None = None
    lon: float | None = None
    center: dict[str, float] = Field(default_factory=dict)
    tags: dict[str, str] = Field(default_factory=dict)

class OSMResponse(BaseModel):
    elements: list[OSMElement]

@app.get("/discovery/categories")
async def discovery_categories():
    return list(DISCOVERY_TAGS)

@app.post("/discovery/run")
async def discover(data: DiscoveryInput):
    if any(category not in DISCOVERY_TAGS for category in data.categories):
        raise HTTPException(422, "Unknown discovery category")
    clauses = []
    for category in dict.fromkeys(data.categories):
        key, value = DISCOVERY_TAGS[category]
        tag = f'["{key}"]' if value == "*" else f'["{key}"="{value}"]'
        clauses.append(f'nwr(around:{data.radius_m},{data.latitude},{data.longitude}){tag};')
    query = f'[out:json][timeout:25];({"".join(clauses)});out center {data.limit * 3};'
    try:
        async with httpx.AsyncClient(timeout=35, headers={
            "User-Agent": "TeamTaurusClientFinder/1.0 (https://github.com/charan7-hub/client-finder-agent)"
        }) as client:
            response = await client.post("https://overpass-api.de/api/interpreter", data={"data": query})
            response.raise_for_status()
            result = OSMResponse.model_validate(response.json())
    except httpx.HTTPStatusError as exc:
        status = exc.response.status_code
        raise HTTPException(502, f"OpenStreetMap Overpass returned HTTP {status}. Please try again later.")
    except (httpx.RequestError, ValueError):
        raise HTTPException(502, "OpenStreetMap discovery is unavailable or returned invalid data")
    created = existing = 0
    async with Session() as s:
        for element in result.elements:
            tags = element.tags
            if not tags.get("name"):
                continue
            source_key = f"osm:{element.type}:{element.id}"
            if await s.scalar(select(BusinessSource.id).where(BusinessSource.source_key == source_key)):
                existing += 1
                continue
            category = next((c for c in data.categories if
                (DISCOVERY_TAGS[c][1] == "*" and DISCOVERY_TAGS[c][0] in tags) or
                tags.get(DISCOVERY_TAGS[c][0]) == DISCOVERY_TAGS[c][1]), "Business")
            lead = Lead(company=tags["name"][:200], industry=category, source="OpenStreetMap")
            s.add(lead)
            await s.flush()
            address = ", ".join(tags[k] for k in ("addr:housenumber", "addr:street", "addr:city", "addr:postcode") if tags.get(k))
            s.add(BusinessSource(lead_id=lead.id, source_key=source_key,
                latitude=element.lat if element.lat is not None else element.center.get("lat"),
                longitude=element.lon if element.lon is not None else element.center.get("lon"),
                address=address, website=tags.get("website", ""),
                source_url=f"https://www.openstreetmap.org/{element.type}/{element.id}"))
            created += 1
            if created >= data.limit:
                break
        await s.commit()
    return {"created": created, "existing": existing}

@app.get("/leads/{lead_id}/notes")
async def list_notes(lead_id: int):
    async with Session() as s:
        await require_lead(s, lead_id)
        return [record(x) for x in (await s.scalars(select(LeadNote).where(LeadNote.lead_id == lead_id).order_by(LeadNote.id.desc()))).all()]

@app.post("/leads/{lead_id}/notes", status_code=201)
async def add_note(lead_id: int, data: NoteInput):
    async with Session() as s:
        await require_lead(s, lead_id)
        obj = LeadNote(lead_id=lead_id, body=data.body)
        s.add(obj)
        s.add(Activity(lead_id=lead_id, action="Note added"))
        await s.commit()
        return record(obj)

@app.get("/leads")
async def leads():
    async with Session() as s:
        return [record(x) for x in (await s.scalars(select(Lead).order_by(Lead.id.desc()))).all()]

@app.post("/leads", status_code=201)
async def create_lead(data: LeadInput):
    from sqlalchemy.exc import IntegrityError
    async with Session() as s:
        obj = Lead(**data.model_dump())
        s.add(obj)
        try:
            await s.flush()
            s.add(Activity(lead_id=obj.id, action="Lead created"))
            await s.commit()
        except IntegrityError:
            await s.rollback()
            raise HTTPException(409, "Email already exists")
        return record(obj)

@app.put("/leads/{lead_id}")
async def update_lead(lead_id: int, data: LeadInput):
    from sqlalchemy.exc import IntegrityError
    async with Session() as s:
        obj = await require_lead(s, lead_id)
        for k,v in data.model_dump().items():
            setattr(obj,k,v)
        s.add(Activity(lead_id=lead_id, action="Lead updated"))
        try:
            await s.commit()
        except IntegrityError:
            await s.rollback()
            raise HTTPException(409, "Email already exists")
        return record(obj)

@app.put("/leads/{lead_id}/research")
async def save_research(lead_id: int, data: ResearchInput):
    async with Session() as s:
        await require_lead(s, lead_id)
        obj = await s.scalar(select(Research).where(Research.lead_id == lead_id))
        if obj is None:
            obj = Research(lead_id=lead_id)
            s.add(obj)
        for k,v in data.model_dump().items():
            setattr(obj,k,v)
        s.add(Activity(lead_id=lead_id, action="Research saved"))
        await s.commit()
        return record(obj)

@app.get("/research")
async def research():
    async with Session() as s:
        return [record(x) for x in (await s.scalars(select(Research))).all()]

@app.get("/drafts")
async def drafts():
    async with Session() as s:
        return [record(x) for x in (await s.scalars(select(Draft).order_by(Draft.id.desc()))).all()]

@app.post("/drafts", status_code=201)
async def create_draft(data: DraftInput):
    async with Session() as s:
        await require_lead(s, data.lead_id)
        obj = Draft(**data.model_dump())
        s.add(obj)
        s.add(Activity(lead_id=data.lead_id, action="Draft created"))
        await s.commit()
        return record(obj)

@app.put("/drafts/{draft_id}/approve")
async def approve(draft_id: int):
    async with Session() as s:
        obj = await s.get(Draft, draft_id)
        if not obj:
            raise HTTPException(404, "Draft not found")
        if obj.status != "Pending":
            raise HTTPException(409, "Draft already reviewed")
        obj.status = "Approved"
        s.add(Activity(lead_id=obj.lead_id, action="Draft approved"))
        await s.commit()
        return record(obj)

@app.get("/followups")
async def followups():
    async with Session() as s:
        return [record(x) for x in (await s.scalars(select(Followup))).all()]

class FollowupInput(BaseModel):
    lead_id: int
    due_at: datetime

@app.post("/followups", status_code=201)
async def create_followup(data: FollowupInput):
    async with Session() as s:
        await require_lead(s, data.lead_id)
        obj = Followup(**data.model_dump())
        s.add(obj)
        s.add(Activity(lead_id=data.lead_id, action="Follow-up scheduled"))
        await s.commit()
        return record(obj)

@app.put("/followups/{followup_id}/cancel")
async def cancel_followup(followup_id: int):
    async with Session() as s:
        obj = await s.get(Followup, followup_id)
        if not obj:
            raise HTTPException(404, "Follow-up not found")
        obj.status = "Cancelled"
        s.add(Activity(lead_id=obj.lead_id, action="Follow-up cancelled"))
        await s.commit()
        return record(obj)

@app.get("/overview")
async def overview():
    async with Session() as s:
        async def count(model, *conditions):
            return await s.scalar(select(func.count()).select_from(model).where(*conditions))
        return {"leads": await count(Lead), "qualified": await count(Lead, Lead.status == "Qualified"),
                "pending": await count(Draft, Draft.status == "Pending"),
                "approved": await count(Draft, Draft.status == "Approved"),
                "followups": await count(Followup, Followup.status == "Scheduled")}

from .intelligence import router as intelligence_router
app.include_router(intelligence_router)
from .jobs import router as jobs_router
app.include_router(jobs_router)
from .geography import router as geography_router
app.include_router(geography_router)

