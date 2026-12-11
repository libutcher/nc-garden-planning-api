"""REST endpoints for outdoor planting in Central North Carolina."""
import logging
import os
from contextlib import asynccontextmanager
from datetime import date, timedelta
from enum import Enum
from typing import Annotated

from fastapi import FastAPI, HTTPException, Query
from pydantic import BaseModel, Field

from app.db import Database

SOURCE_URL = "https://content.ces.ncsu.edu/central-north-carolina-planting-calendar-for-annual-vegetables-fruits-and-herbs"
REGION = "Central North Carolina"
TYPICAL_HARDINESS_ZONES = ["7b", "8a"]
HARDINESS_ZONE_MAP_YEAR = 2023
HARDINESS_ZONE_SOURCE = "https://planthardiness.ars.usda.gov/"
logger = logging.getLogger(__name__)


class Method(str, Enum):
    seed = "seed"
    transplant = "transplant"


class Boundary(BaseModel):
    month: int = Field(ge=1, le=12)
    half: int = Field(ge=1, le=2, description="1 = days 1–14; 2 = day 15 through the last day of the month.")


class Window(BaseModel):
    method: Method
    start: Boundary
    end: Boundary
    days_to_harvest_min: int
    days_to_harvest_max: int


class Crop(BaseModel):
    id: str
    name: str
    spacing_inches_min: int
    spacing_inches_max: int
    planting_windows: list[Window]


class CalendarEntry(BaseModel):
    crop_id: str
    crop_name: str
    window: Window


class HarvestEstimate(BaseModel):
    crop_id: str
    method: Method
    planting_date: date
    earliest_harvest: date
    latest_harvest: date


class ServiceOverview(BaseModel):
    name: str
    region: str
    typical_hardiness_zones: list[str] = Field(
        description="Typical USDA plant hardiness zones in the region, for context only. "
        "Planting recommendations are specific to Central North Carolina."
    )
    hardiness_zone_map_year: int = Field(description="Edition year of the USDA plant hardiness zone map.")
    hardiness_zone_source: str = Field(description="Source of the regional hardiness zone information.")
    docs: str
    openapi: str
    source: str
    health: str


class Error(BaseModel):
    detail: str


class ValidationIssue(BaseModel):
    loc: list[str | int]
    msg: str
    type: str


class ValidationErrorResponse(BaseModel):
    detail: list[ValidationIssue]


Month = Annotated[int, Query(ge=1, le=12, description="Calendar month (1 = January, 12 = December).")]


def boundary(slot: int):
    return {"month": (slot - 1) // 2 + 1, "half": (slot - 1) % 2 + 1}


def window_response(w):
    return {
        "method": w["method"],
        "start": boundary(w["start_slot"]),
        "end": boundary(w["end_slot"]),
        "days_to_harvest_min": w["days_to_harvest_min"],
        "days_to_harvest_max": w["days_to_harvest_max"],
    }


def crop_response(crop):
    return {**crop, "planting_windows": [window_response(w) for w in crop["planting_windows"]]}


def matches(w, month, method):
    return (method is None or w["method"] == method) and (
        month is None or w["start_slot"] <= month * 2 and w["end_slot"] >= month * 2 - 1
    )


def create_app(database_url=None, sqlite_path=None):
    db = Database(
        database_url if database_url is not None else os.getenv("DATABASE_URL"),
        sqlite_path or os.getenv("SQLITE_PATH", "garden.db"),
    )

    @asynccontextmanager
    async def lifespan(application):
        db.initialize()
        yield

    app = FastAPI(
        title="NC Garden Planning API",
        version="0.1.0",
        description=(
            "Outdoor planting windows and harvest estimates for selected annual vegetables in "
            "Central North Carolina. Dates are approximate and vary with weather and cultivar. "
            f"Source: [NC State Extension planting calendar]({SOURCE_URL})."
        ),
        lifespan=lifespan,
    )

    def read_crops():
        try:
            return db.crops()
        except Exception:
            logger.exception("Unable to read crop catalog")
            raise HTTPException(503, "Crop catalog is temporarily unavailable.") from None

    def find_crop(crop_id):
        crop = next((c for c in read_crops() if c["id"] == crop_id), None)
        if crop is None:
            raise HTTPException(404, "Crop not found.")
        return crop

    @app.get("/", response_model=ServiceOverview, tags=["Service"])
    def overview():
        """Find the API reference, data source, and health endpoint."""
        return {
            "name": app.title,
            "region": REGION,
            "typical_hardiness_zones": TYPICAL_HARDINESS_ZONES,
            "hardiness_zone_map_year": HARDINESS_ZONE_MAP_YEAR,
            "hardiness_zone_source": HARDINESS_ZONE_SOURCE,
            "docs": "/docs",
            "openapi": "/openapi.json",
            "source": SOURCE_URL,
            "health": "/health",
        }

    @app.get("/health", tags=["Service"], responses={503: {"model": Error}})
    def health():
        """Check that the database is reachable."""
        try:
            with db.connect() as conn:
                conn.execute("SELECT 1 FROM crops LIMIT 1").fetchone()
        except Exception:
            logger.exception("Database health check failed")
            raise HTTPException(503, "Database unavailable.") from None
        return {"status": "ok"}

    @app.get("/crops", response_model=list[Crop], tags=["Crops"], responses={503: {"model": Error}})
    def list_crops(month: Month | None = None, method: Method | None = None):
        """List crops. Optional filters match a planting window; all windows for matching crops are returned."""
        return [crop_response(c) for c in read_crops()
                if any(matches(w, month, method) for w in c["planting_windows"])]

    @app.get("/crops/{crop_id}", response_model=Crop, tags=["Crops"],
             responses={404: {"model": Error}, 503: {"model": Error}})
    def get_crop(crop_id: str):
        """Get spacing and seasonal planting windows for one crop by its stable ID."""
        return crop_response(find_crop(crop_id))

    @app.get("/calendar", response_model=list[CalendarEntry], tags=["Planning"],
             responses={503: {"model": Error}})
    def calendar(month: Month, method: Method | None = None):
        """List individual planting windows that overlap the selected month."""
        return [{"crop_id": c["id"], "crop_name": c["name"], "window": window_response(w)}
                for c in read_crops() for w in c["planting_windows"] if matches(w, month, method)]

    @app.get("/harvest-estimate", response_model=HarvestEstimate, tags=["Planning"],
             responses={404: {"model": Error}, 422: {"model": Error | ValidationErrorResponse},
                        503: {"model": Error}})
    def harvest_estimate(crop_id: str, planting_date: date, method: Method):
        """Estimate a harvest date range for a supported outdoor planting date and method."""
        crop = find_crop(crop_id)
        slot = (planting_date.month - 1) * 2 + (1 if planting_date.day < 15 else 2)
        window = next((w for w in crop["planting_windows"]
                       if w["method"] == method and w["start_slot"] <= slot <= w["end_slot"]), None)
        if window is None:
            raise HTTPException(422, "Planting date or method is outside the recommended windows.")
        try:
            earliest = planting_date + timedelta(days=window["days_to_harvest_min"])
            latest = planting_date + timedelta(days=window["days_to_harvest_max"])
        except OverflowError:
            raise HTTPException(422, "Harvest estimate exceeds the supported date range.") from None
        return {"crop_id": crop_id, "method": method, "planting_date": planting_date,
                "earliest_harvest": earliest, "latest_harvest": latest}

    return app


app = create_app()
