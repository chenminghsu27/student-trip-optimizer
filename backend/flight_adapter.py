from datetime import datetime
from math import isfinite
import re

from models import Flight, FlightSegment
from provider_errors import InvalidListingError


def normalize_segment(raw: dict) -> FlightSegment:
    segment: FlightSegment = {}
    for field in ("airline", "flight_number"):
        value = raw.get(field)
        if isinstance(value, str) and value.strip():
            segment[field] = value.strip()

    logo = raw.get("airline_logo")
    if isinstance(logo, str) and re.fullmatch(
        r"https://www\.gstatic\.com/flights/airline_logos/\d+px/[A-Za-z0-9_-]+\.png", logo
    ):
        segment["airline_logo"] = logo

    for endpoint in ("departure", "arrival"):
        airport = raw.get(f"{endpoint}_airport")
        if not isinstance(airport, dict):
            continue
        code = airport.get("id")
        if isinstance(code, str) and code.strip():
            segment[f"{endpoint}_airport"] = code.strip()
        timestamp = airport.get("time")
        if isinstance(timestamp, str):
            try:
                datetime.strptime(timestamp, "%Y-%m-%d %H:%M")
            except ValueError:
                continue
            segment[endpoint] = timestamp

    duration = raw.get("duration")
    if type(duration) is int and duration > 0:
        segment["duration"] = duration
    return segment


def adapt_flight_offer(offer: dict) -> Flight:
    """Convert a SerpApi one-way offer into the internal Flight format."""

    if offer.get("type") != "One way":
        raise InvalidListingError("Expected a one-way flight offer")

    segments = offer.get("flights")

    if not isinstance(segments, list) or not segments or not all(
        isinstance(segment, dict) for segment in segments
    ):
        raise InvalidListingError("Flight offer has no valid segments")

    price = offer.get("price")

    if isinstance(price, bool) or not isinstance(price, (int, float)):
        raise InvalidListingError("Invalid flight price")

    try:
        price = float(price)
    except OverflowError:
        raise InvalidListingError("Invalid flight price") from None
    if not isfinite(price) or price < 0:
        raise InvalidListingError("Flight price must be finite and non-negative")

    try:
        departure = segments[0]["departure_airport"]["time"]
        arrival = segments[-1]["arrival_airport"]["time"]

        departure_dt = datetime.strptime(departure, "%Y-%m-%d %H:%M")
        arrival_dt = datetime.strptime(arrival, "%Y-%m-%d %H:%M")

    except (KeyError, TypeError, ValueError):
        raise InvalidListingError("Invalid flight time data") from None

    if departure_dt >= arrival_dt:
        raise InvalidListingError("Flight arrival must be after departure")

    # Build the required flight data
    flight: Flight = {
        "price": price,
        "departure": departure,
        "arrival": arrival,
    }

    # Extract optional airport information
    departure_airport = segments[0]["departure_airport"].get("id")
    arrival_airport = segments[-1]["arrival_airport"].get("id")

    if isinstance(departure_airport, str) and departure_airport.strip():
        flight["departure_airport"] = departure_airport

    if isinstance(arrival_airport, str) and arrival_airport.strip():
        flight["arrival_airport"] = arrival_airport

    # Total journey duration in minutes
    duration = offer.get("total_duration")

    if type(duration) is int and duration > 0:
        flight["duration"] = duration

    # Number of connections
    flight["stops"] = len(segments) - 1
    flight["segments"] = [normalize_segment(segment) for segment in segments]

    return flight
