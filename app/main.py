"""REST endpoints for outdoor planting in Central North Carolina."""
import logging
import os
from datetime import date, timedelta
from enum import Enum
from typing import Annotated, Any, Literal

from fastapi import FastAPI, HTTPException, Path, Query
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel, ConfigDict, Field

from app.db import Database

SOURCE_URL = "https://content.ces.ncsu.edu/central-north-carolina-planting-calendar-for-annual-vegetables-fruits-and-herbs"
REGION = "Central North Carolina"
TYPICAL_HARDINESS_ZONES = ["7b", "8a"]
HARDINESS_ZONE_MAP_YEAR = 2023
HARDINESS_ZONE_SOURCE = "https://planthardiness.ars.usda.gov/"
logger = logging.getLogger(__name__)

CROP_NOT_FOUND = "Crop not found. Use GET /crops to find a valid crop ID."
METHOD_NOT_RECOMMENDED = (
    "The planting method is not recommended for this crop. "
    "Use GET /crops/{crop_id} to check its supported methods."
)
DATE_NOT_RECOMMENDED = (
    "The planting date is outside the recommended windows for this crop and method."
    " Use GET /crops/{crop_id} to check its planting windows."
)
HARVEST_OUT_OF_RANGE = (
    "The estimated harvest date falls outside the supported date range. Enter an earlier planting date."
)
CATALOG_UNAVAILABLE = "Crop catalog is temporarily unavailable."
DATABASE_UNAVAILABLE = "Database unavailable."
METHOD_DESCRIPTION = "Planting method: `seed` = direct sowing outdoors; `transplant` = moving established seedlings outdoors."


def error_response(message):
    return {"model": Error, "content": {"application/json": {"example": {"detail": message}}}}


class Method(str, Enum):
    """Planting method: `seed` = direct sowing outdoors; `transplant` = moving established seedlings outdoors."""

    seed = "seed"
    transplant = "transplant"


# Illustrative records from the source catalog. Tests verify these against live responses.
ARUGULA_EXAMPLE = {
    "id": "arugula", "name": "Arugula",
    "spacing_inches_min": 6, "spacing_inches_max": 9,
    "planting_windows": [
        {"method": "seed", "start": {"month": 2, "half": 1}, "end": {"month": 3, "half": 2},
         "days_to_harvest_min": 40, "days_to_harvest_max": 50},
        {"method": "seed", "start": {"month": 8, "half": 1}, "end": {"month": 9, "half": 2},
         "days_to_harvest_min": 40, "days_to_harvest_max": 50},
    ],
}
CALENDAR_EXAMPLE = {
    "crop_id": "sweet-corn", "crop_name": "Sweet corn",
    "window": {
        "method": "seed", "start": {"month": 3, "half": 2}, "end": {"month": 5, "half": 2},
        "days_to_harvest_min": 85, "days_to_harvest_max": 90,
    },
}
HARVEST_EXAMPLE = {
    "crop_id": "sweet-corn", "method": "seed", "planting_date": "2027-04-15",
    "earliest_harvest": "2027-07-09", "latest_harvest": "2027-07-14",
}


class Boundary(BaseModel):
    month: int = Field(ge=1, le=12, description="Calendar month (1 = January, 12 = December).")
    half: int = Field(ge=1, le=2, description="1 = days 1–14; 2 = day 15 through the last day of the month, including February 29 in leap years.")


class Window(BaseModel):
    method: Method = Field(description=METHOD_DESCRIPTION)
    start: Boundary = Field(description="First half-month period in the recommended planting window, inclusive.")
    end: Boundary = Field(description="Last half-month period in the recommended planting window, inclusive.")
    days_to_harvest_min: int = Field(description="Minimum estimated days from outdoor planting to harvest.")
    days_to_harvest_max: int = Field(description="Maximum estimated days from outdoor planting to harvest.")


class Crop(BaseModel):
    model_config = ConfigDict(json_schema_extra={"examples": [ARUGULA_EXAMPLE]})

    id: str = Field(description="Stable, lowercase crop identifier.")
    name: str = Field(description="Human-readable crop name.")
    spacing_inches_min: int = Field(description="Minimum recommended spacing between plants in a row, in inches.")
    spacing_inches_max: int = Field(description="Maximum recommended spacing between plants in a row, in inches.")
    planting_windows: list[Window] = Field(description="All recommended outdoor planting windows for the crop.")


class CalendarEntry(BaseModel):
    model_config = ConfigDict(json_schema_extra={"examples": [CALENDAR_EXAMPLE]})

    crop_id: str = Field(description="Stable crop identifier.")
    crop_name: str = Field(description="Human-readable crop name.")
    window: Window = Field(description="Full planting window that overlaps the requested month and matches the method filter, if provided.")


class HarvestEstimate(BaseModel):
    model_config = ConfigDict(json_schema_extra={"examples": [HARVEST_EXAMPLE]})

    crop_id: str = Field(description="Stable crop identifier.")
    method: Method = Field(description=METHOD_DESCRIPTION)
    planting_date: date = Field(description="Outdoor planting date (YYYY-MM-DD).")
    earliest_harvest: date = Field(description="Earliest estimated harvest date (YYYY-MM-DD).")
    latest_harvest: date = Field(description="Latest estimated harvest date (YYYY-MM-DD).")


class ServiceOverview(BaseModel):
    name: str = Field(description="Name of the API.", examples=["NC Garden Planning API"])
    region: str = Field(description="Geographic region covered by the planting recommendations.", examples=[REGION])
    typical_hardiness_zones: list[str] = Field(
        description="Typical USDA plant hardiness zones in the region, for context only. "
        "Planting recommendations are specific to Central North Carolina.",
        examples=[TYPICAL_HARDINESS_ZONES],
    )
    hardiness_zone_map_year: int = Field(description="Edition year of the USDA plant hardiness zone map.", examples=[HARDINESS_ZONE_MAP_YEAR])
    hardiness_zone_source: str = Field(description="Source of the regional hardiness zone information.", examples=[HARDINESS_ZONE_SOURCE])
    docs: str = Field(description="Relative path to the interactive API reference.", examples=["/docs"])
    openapi: str = Field(description="Relative path to the machine-readable OpenAPI document.", examples=["/openapi.json"])
    source: str = Field(description="URL of the planting calendar used to create the crop catalog.", examples=[SOURCE_URL])
    health: str = Field(description="Relative path to the database health endpoint.", examples=["/health"])


class Health(BaseModel):
    status: Literal["ok"] = Field(description="The database is reachable.", examples=["ok"])


class Error(BaseModel):
    """Application error. For HTTP 503, wait and retry. If you operate the service
    and it remains unavailable, check the service logs and database health."""

    detail: str = Field(description="Human-readable error message and recovery guidance, when available.")


class ValidationIssue(BaseModel):
    loc: list[str | int] = Field(description="Location of the invalid request field.")
    msg: str = Field(description="Human-readable validation message.")
    type: str = Field(description="Machine-readable validation error type.")
    input: Any = Field(default=None, description="Invalid input, if available.")
    ctx: dict[str, Any] | None = Field(default=None, description="Additional context about the validation constraint, when available.")


class ValidationErrorResponse(BaseModel):
    """Request validation errors. Inspect the field locations and messages,
    correct the request, and retry."""

    detail: list[ValidationIssue] = Field(description="Validation errors associated with the request.")


Month = Annotated[int, Query(ge=1, le=12, description="Calendar month (1 = January, 12 = December).", examples=[4])]
OptionalMonth = Annotated[int | None, Query(ge=1, le=12, description="Calendar month (1 = January, 12 = December).", examples=[2])]
MethodFilter = Annotated[Method | None, Query(description=METHOD_DESCRIPTION + " Omit to include both methods.", examples=["seed"])]
CropPath = Annotated[str, Path(description="Stable crop identifier.", examples=["arugula"])]
CropQuery = Annotated[str, Query(description="Stable crop identifier.", examples=["sweet-corn"])]
PlantingDate = Annotated[date, Query(description="Outdoor planting date (YYYY-MM-DD).", examples=["2027-04-15"])]
PlantingMethod = Annotated[Method, Query(description=METHOD_DESCRIPTION, examples=["seed"])]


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

    app = FastAPI(
        title="NC Garden Planning API",
        version="0.1.0",
        description=(
            "Outdoor planting windows and harvest estimates for selected annual vegetables in "
            "Central North Carolina. Dates are approximate and vary with weather and cultivar. "
            f"Source: [NC State Extension planting calendar]({SOURCE_URL})."
        ),
    )

    # Permit the public portfolio to read the public API from a browser.
    app.add_middleware(
        CORSMiddleware,
        allow_origins=["https://libutcher.github.io"],
        allow_methods=["GET"],
        allow_headers=[],
        allow_credentials=False,
    )

    def read_crops():
        try:
            return db.crops()
        except Exception:
            logger.exception("Unable to read crop catalog. If the database is new, "
                             "run python -m scripts.refresh_catalog.")
            raise HTTPException(503, CATALOG_UNAVAILABLE) from None

    def find_crop(crop_id):
        crop = next((c for c in read_crops() if c["id"] == crop_id), None)
        if crop is None:
            raise HTTPException(404, CROP_NOT_FOUND)
        return crop

    @app.get("/", summary="Get API overview", response_model=ServiceOverview, tags=["Service"])
    def overview():
        """Find the API reference, data source, and health endpoint.

        Planting windows are specific to Central North Carolina and may not
        apply to other regions with the same USDA plant hardiness zones.
        """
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

    @app.get("/health", summary="Check service health", response_model=Health, tags=["Service"],
             responses={503: error_response(DATABASE_UNAVAILABLE)})
    def health():
        """Check that the database is reachable."""
        try:
            with db.connect() as conn:
                conn.execute("SELECT 1 FROM crops LIMIT 1").fetchone()
        except Exception:
            logger.exception("Database health check failed. If the database is new, "
                             "run python -m scripts.refresh_catalog.")
            raise HTTPException(503, DATABASE_UNAVAILABLE) from None
        return {"status": "ok"}

    @app.get("/crops", summary="List crops", response_model=list[Crop], tags=["Crops"],
             responses={422: {"model": ValidationErrorResponse}, 503: error_response(CATALOG_UNAVAILABLE)})
    def list_crops(month: OptionalMonth = None, method: MethodFilter = None):
        """List crops and their recommended planting windows. Filter by month, planting method,
        or both to find crops that meet your planting criteria.

        Each matching crop includes its full seasonal planting schedule. If you omit both
        filters, the API returns all crops. If no crops match, it returns an empty array.
        """
        return [crop_response(c) for c in read_crops()
                if any(matches(w, month, method) for w in c["planting_windows"])]

    @app.get("/crops/{crop_id}", summary="Get crop", response_model=Crop, tags=["Crops"],
             responses={404: error_response(CROP_NOT_FOUND), 422: {"model": ValidationErrorResponse},
                        503: error_response(CATALOG_UNAVAILABLE)})
    def get_crop(crop_id: CropPath):
        """Get spacing and seasonal planting windows for one crop by its stable ID.

        Planting windows recur each year and have inclusive half-month boundaries.
        Days to harvest are measured from outdoor planting, not indoor seed starting.
        """
        return crop_response(find_crop(crop_id))

    @app.get("/calendar", summary="List planting windows", response_model=list[CalendarEntry], tags=["Planning"],
             responses={422: {"model": ValidationErrorResponse}, 503: error_response(CATALOG_UNAVAILABLE)})
    def calendar(month: Month, method: MethodFilter = None):
        """Find recommended planting windows for a given month. Optionally filter by planting method.

        Each result includes the full planting window, even if it extends beyond the
        selected month. If no planting windows match, the API returns an empty array.
        """
        return [{"crop_id": c["id"], "crop_name": c["name"], "window": window_response(w)}
                for c in read_crops() for w in c["planting_windows"] if matches(w, month, method)]

    @app.get("/harvest-estimate", summary="Estimate harvest dates", response_model=HarvestEstimate,
             tags=["Planning"], responses={
                 404: error_response(CROP_NOT_FOUND),
                 422: {
                     "model": Error | ValidationErrorResponse,
                     "description": "Invalid request or unsupported harvest estimate.",
                     "content": {"application/json": {"examples": {
                         "unsupported_method": {"value": {"detail": METHOD_NOT_RECOMMENDED}},
                         "outside_planting_window": {"value": {"detail": DATE_NOT_RECOMMENDED}},
                         "date_overflow": {"value": {"detail": HARVEST_OUT_OF_RANGE}},
                         "missing_parameter": {"value": {"detail": [
                             {"type": "missing", "loc": ["query", "planting_date"],
                              "msg": "Field required", "input": None}
                         ]}},
                     }}},
                 },
                 503: error_response(CATALOG_UNAVAILABLE),
             })
    def harvest_estimate(crop_id: CropQuery, planting_date: PlantingDate, method: PlantingMethod):
        """Estimate a harvest date range for a supported outdoor planting date and method.

        Adds the minimum and maximum days to harvest for the matching planting window.
        The estimates do not account for actual growing conditions. An unsupported
        method or out-of-season planting date returns HTTP 422 with recovery guidance.
        """
        crop = find_crop(crop_id)
        slot = (planting_date.month - 1) * 2 + (1 if planting_date.day < 15 else 2)
        method_windows = [w for w in crop["planting_windows"] if w["method"] == method]
        if not method_windows:
            raise HTTPException(422, METHOD_NOT_RECOMMENDED)
        window = next((w for w in method_windows if w["start_slot"] <= slot <= w["end_slot"]), None)
        if window is None:
            raise HTTPException(422, DATE_NOT_RECOMMENDED)
        try:
            earliest = planting_date + timedelta(days=window["days_to_harvest_min"])
            latest = planting_date + timedelta(days=window["days_to_harvest_max"])
        except OverflowError:
            raise HTTPException(422, HARVEST_OUT_OF_RANGE) from None
        return {"crop_id": crop_id, "method": method, "planting_date": planting_date,
                "earliest_harvest": earliest, "latest_harvest": latest}

    return app


app = create_app()
