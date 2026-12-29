import logging
from fastapi.middleware.cors import CORSMiddleware
from fastapi import FastAPI
from typing import Literal
from datetime import datetime, date
from pydantic import BaseModel, Field, field_validator, model_validator
from data import trips, hotels
from flight_calendar import Availability, CalendarRequest, CalendarResponse, search_calendar
from flexible_demo import demo_itineraries
from recommendation_engine import generate_recommendations,generate_flight_itineraries
from data_validator import validate_trips, validate_hotels
from fastapi import HTTPException
from provider_errors import ProviderError, ProviderTimeoutError
from serpapi_client import search_one_way_flights
from serpapi_hotels_client import search_hotels
# ------------------------------------------
# Initialize FastAPI Application
#
# Create the main API instance
# for Student Trip Optimizer.
# ------------------------------------------

app = FastAPI(
    title="Student Trip Optimizer API",
    description=(
        "An API that helps students compare "
        "flight and accommodation options "
        "based on cost, usable travel time, "
        "and personal preferences."
    ),
    version="5.2.0",
    contact={
        "name": "Student Trip Optimizer Team"
    }
)
# ------------------------------------------
# CORS Configuration
#
# Allow the React development server
# to communicate with FastAPI.
# ------------------------------------------

app.add_middleware(
    CORSMiddleware,
    allow_origins=[
        "http://localhost:5173",
        "http://127.0.0.1:5173",
        "https://student-trip-optimizer.vercel.app",
    ],
    allow_credentials=False,
    allow_methods=["GET", "POST"],
    allow_headers=["Content-Type"],
)
logger = logging.getLogger(__name__)
# ------------------------------------------
# Root Endpoint
#
# Return basic information
# about the API.
# ------------------------------------------

@app.get("/")
def root():

    return {
        "message": "Welcome to Student Trip Optimizer API",
        "version": "5.0.0"
    }


# ------------------------------------------
# Health Check Endpoint
#
# Verify that the API server
# is running successfully.
# ------------------------------------------

@app.get("/health")
def health_check():

    return {
        "status": "healthy"
    }
# ------------------------------------------
# Trip Preferences Request Model
#
# Validate user preferences received
# through the REST API.
# ------------------------------------------


class TripPreferencesRequest(BaseModel):
    search_mode: Literal["demo", "live"] = "demo"
    adults: int = Field(default=1, ge=1, le=8)
    value_of_time: float | None = Field(
    default=None,
    gt=0,
    le=100,
    description="User-defined value of usable travel time in AUD/hour."
    )
    # V6.8 — Travel Search
    origin: Literal["MEL", "SYD", "BNE"]
    destination: Literal["MEL", "SYD", "BNE"]

    departure_date: date
    return_date: date
    availability: Availability | None = None

    # Existing preferences
    max_budget: float = Field(gt=0)

    earliest_departure: str
    latest_arrival: str

    allow_overnight_flights: bool

    travel_style: Literal[
        "budget",
        "balanced",
        "time-focused"
    ]

    @field_validator(
        "earliest_departure",
        "latest_arrival"
    )
    @classmethod
    def validate_time(cls, value: str) -> str:
        try:
            datetime.strptime(value, "%H:%M")
        except ValueError:
            raise ValueError(
                "Time must use HH:MM format."
            ) from None

        return value

    @model_validator(mode="after")
    def validate_search(self):

        if self.origin == self.destination:
            raise ValueError(
                "Origin and destination must be different."
            )

        if self.return_date <= self.departure_date:
            raise ValueError(
                "Return date must be after departure date."
            )

        if self.availability and (self.departure_date, self.return_date) not in self.availability.pairs():
            raise ValueError("Selected dates must match the window and trip duration.")
        return self

# ------------------------------------------
# Recommendation Data Model
#
# Define the structure of trip
# recommendation results.
# ------------------------------------------

class RecommendationData(BaseModel):
    recommendations: dict
    pareto_trips: list[dict]
    top_50_trips: list[dict]
# ------------------------------------------
# Response Metadata Model
#
# Provide additional information
# about the recommendation results.
# ------------------------------------------

class RecommendationMeta(BaseModel):

    filtered_count: int = Field(ge=0)
    pareto_count: int = Field(ge=0)
# ------------------------------------------
# Recommendation Response Model
#
# Define the standard API response
# for successful recommendations.
# ------------------------------------------

class RecommendationResponse(BaseModel):

    status: Literal["success"]
    data: RecommendationData
    meta: RecommendationMeta
# ------------------------------------------
# Generate Trip Recommendations
#
# Execute the recommendation engine
# and handle application errors.
# ------------------------------------------




class LiveSearchError(ValueError):
    """A user-correctable live search constraint."""


def within_window(flight: dict, window: Availability | None) -> bool:
    return window is None or all(
        window.available_from <= datetime.fromisoformat(flight[field]).date() <= window.available_until
        for field in ("departure", "arrival")
    )


@app.post("/calendar", response_model=CalendarResponse)
def get_calendar(request: CalendarRequest):
    try:
        return search_calendar(request)
    except ProviderTimeoutError:
        raise HTTPException(504, "Calendar search timed out. Please try again.") from None
    except ProviderError:
        raise HTTPException(502, "Calendar prices are temporarily unavailable.") from None
    except Exception:
        logger.error("Unexpected calendar search error")
        raise HTTPException(500, "Internal server error.") from None


def get_live_trip_data(
    preferences: TripPreferencesRequest,
) -> tuple[list[dict], list[dict]]:
    """Fetch and prepare real flights and hotels."""

    if preferences.adults != 1:
        raise LiveSearchError(
            "Live Mode currently supports one traveller only."
        )

    if preferences.departure_date < date.today():
        raise LiveSearchError(
            "Departure date cannot be in the past."
        )

    origin = preferences.origin
    destination = preferences.destination

    departure_date = preferences.departure_date.isoformat()
    return_date = preferences.return_date.isoformat()

    # 1. Search outbound flights
    outbound_flights = search_one_way_flights(
        origin,
        destination,
        departure_date,
    )
    outbound_flights = [
        flight for flight in outbound_flights if within_window(flight, preferences.availability)
    ]
    if not outbound_flights:
        return [], []

    # 2. Search return flights
    return_flights = search_one_way_flights(
        destination,
        origin,
        return_date,
    )
    return_flights = [
        flight for flight in return_flights if within_window(flight, preferences.availability)
    ]
    if not return_flights:
        return [], []

    # 3. Limit candidate volume for MVP
    # This is a price-first shortlist, not a global optimum.
    outbound_flights = sorted(
        outbound_flights,
        key=lambda flight: flight["price"],
    )[:15]

    return_flights = sorted(
        return_flights,
        key=lambda flight: flight["price"],
    )[:15]

    # 4. Generate round-trip flight itineraries
    itineraries = generate_flight_itineraries(
        outbound_flights,
        return_flights,
    )

    if not itineraries:
        return [], []

    validated_trips = validate_trips(itineraries)

    # 5. Search hotels for the same dates
    live_hotels = search_hotels(
        destination=destination,
        check_in_date=departure_date,
        check_out_date=return_date,
        adults=preferences.adults,
        max_results=20,
    )
    if not live_hotels:
        return [], []

    live_hotels = sorted(
        live_hotels,
        key=lambda hotel: hotel["total_price"],
    )[:10]

    validated_hotels = validate_hotels(live_hotels)

    return validated_trips, validated_hotels

@app.post(
    "/recommendations",
    response_model=RecommendationResponse,
    summary="Generate trip recommendations",
    description=(
        "Compare flight and hotel combinations "
        "using total cost, usable travel hours, "
        "flight penalties, and Pareto optimization."
    ),
    responses={
        400: {
            "description": "Invalid travel preferences"
        },
        422: {
            "description": "Request validation failed"
        },
        500: {
            "description": "Internal server error"
        },
        502: {
            "description": "Travel provider unavailable"
        },
        504: {
            "description": "Travel provider timeout"
        }
    }
)
def get_recommendations(
    preferences: TripPreferencesRequest,
):
    """Generate recommendations using demo or live data."""

    demo_origin = "MEL"
    demo_destination = "SYD"
    demo_departure = date(2026, 11, 10)
    demo_return = date(2026, 11, 13)

    is_demo_search = (
        preferences.origin == demo_origin
        and preferences.destination == demo_destination
        and (
            preferences.availability is not None
            or (preferences.departure_date == demo_departure and preferences.return_date == demo_return)
        )
    )

    if preferences.search_mode == "demo" and not is_demo_search:
        raise HTTPException(
            status_code=400,
            detail=(
                "Demo Mode currently supports only "
                "MEL to SYD, 10–13 November 2026."
            ),
        )

    try:
        engine_preferences = preferences.model_dump(
            exclude={
                "search_mode",
                "adults",
                "origin",
                "destination",
                "departure_date",
                "return_date",
                "availability",
            }
        )

        if preferences.search_mode == "live":
            validated_trips, validated_hotels = get_live_trip_data(preferences)

        try:
            if preferences.search_mode == "demo":
                demo_trips = trips
                if preferences.availability:
                    demo_trips = demo_itineraries(preferences.departure_date, preferences.return_date)
                    demo_trips = [
                        trip for trip in demo_trips
                        if within_window(trip["outbound"], preferences.availability)
                        and within_window(trip["return"], preferences.availability)
                    ]
                validated_trips = validate_trips(demo_trips)
                validated_hotels = validate_hotels(hotels)

            result = generate_recommendations(
                validated_trips,
                validated_hotels,
                engine_preferences,
            )
        except ValueError as error:
            raise HTTPException(status_code=400, detail=str(error)) from None
    except HTTPException:
        raise
    except LiveSearchError as error:
        raise HTTPException(status_code=400, detail=str(error)) from None
    except ProviderTimeoutError as error:
        logger.warning("Travel search failed provider=%s reason=%s", error.provider, error.reason)
        raise HTTPException(
            status_code=504,
            detail="Live travel search timed out. Please try again.",
        ) from None
    except ProviderError as error:
        logger.warning("Travel search failed provider=%s reason=%s", error.provider, error.reason)
        raise HTTPException(
            status_code=502,
            detail="Live travel search is temporarily unavailable.",
        ) from None
    except Exception:
        logger.error("Unexpected recommendation error")
        raise HTTPException(
            status_code=500,
            detail="Internal server error.",
        ) from None

    filtered_trips = result["filtered_trips"]
    pareto_trips = result["pareto_trips"]
    top_50_trips = result["top_50_trips"]

    return RecommendationResponse(
        status="success",
        data=RecommendationData(
            recommendations=result["recommendations"],
            pareto_trips=pareto_trips,
            top_50_trips=top_50_trips,
        ),
        meta=RecommendationMeta(
            filtered_count=len(filtered_trips),
            pareto_count=len(pareto_trips),
        ),
    )
