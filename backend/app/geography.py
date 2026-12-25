import asyncio
import time
from typing import Annotated

import httpx
from fastapi import APIRouter, HTTPException, Query
from pydantic import BaseModel, Field

router = APIRouter()
_lock = asyncio.Lock()
_last_request = 0.0
_cache: dict[tuple[str, str], tuple[float, list[dict]]] = {}


class PostalPlace(BaseModel):
    label: str
    latitude: float = Field(ge=-90, le=90)
    longitude: float = Field(ge=-180, le=180)


@router.get("/geography/postal")
async def postal_search(
    postal_code: Annotated[str, Query(min_length=2, max_length=16, pattern=r"^[A-Za-z0-9 -]+$")],
    country: Annotated[str, Query(min_length=2, max_length=2, pattern=r"^[A-Za-z]{2}$")],
):
    global _last_request
    key = (country.lower(), postal_code.strip().upper())
    async with _lock:
        cached = _cache.get(key)
        if cached and time.monotonic() - cached[0] < 86400:
            return cached[1]
        await asyncio.sleep(max(0, 1.1 - (time.monotonic() - _last_request)))
        _last_request = time.monotonic()
        try:
            async with httpx.AsyncClient(timeout=20, headers={
                "User-Agent": "TeamTaurusClientFinder/1.0 (https://github.com/charan7-hub/client-finder-agent)"
            }) as client:
                response = await client.get("https://nominatim.openstreetmap.org/search", params={
                    "postalcode": key[1], "countrycodes": key[0], "format": "jsonv2", "limit": 5
                })
                response.raise_for_status()
                places = [PostalPlace(label=row["display_name"], latitude=row["lat"],
                                      longitude=row["lon"]).model_dump()
                          for row in response.json()]
        except (httpx.HTTPError, ValueError, KeyError, TypeError):
            raise HTTPException(502, "Postal lookup is temporarily unavailable. Please try again.")
        if len(_cache) >= 1000:
            _cache.clear()
        _cache[key] = (time.monotonic(), places)
        return places
