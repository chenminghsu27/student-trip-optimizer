from datetime import datetime
from math import isfinite

from models import Flight
from provider_errors import InvalidListingError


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

    return flight
