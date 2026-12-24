
from datetime import date, datetime
from math import isfinite
from urllib.parse import parse_qsl, urlsplit

from models import Hotel
from provider_errors import InvalidListingError


def parse_hotel_time(value: str) -> str:
    """Convert Google Hotels time into HH:MM format."""

    if not isinstance(value, str):
        raise InvalidListingError("Invalid hotel time.")

    normalized = value.replace("\u202f", " ").replace("\xa0", " ")

    try:
        return datetime.strptime(normalized.strip(), "%I:%M %p").strftime("%H:%M")
    except ValueError:
        raise InvalidListingError("Invalid hotel time.") from None


def safe_hotel_link(value: object) -> bool:
    if not isinstance(value, str):
        return False
    try:
        url = urlsplit(value)
    except ValueError:
        return False
    return (
        url.scheme in ("http", "https")
        and bool(url.hostname)
        and url.username is None
        and not any(key.lower() == "api_key" for key, _ in parse_qsl(url.query))
    )


def adapt_hotel_property(
    property_data: dict,
    check_in_date: str,
    check_out_date: str,
    adults: int = 1,
    currency: str = "AUD",
) -> Hotel:
    """Convert one Google Hotels property into a Hotel."""

    start = date.fromisoformat(check_in_date)
    end = date.fromisoformat(check_out_date)

    if end <= start:
        raise ValueError(
            "Check-out date must be after check-in date."
        )

    if adults < 1:
        raise ValueError("Adults must be positive.")

    if property_data.get("type") != "hotel":
        raise InvalidListingError("Property must be a hotel.")

    nightly = property_data.get("rate_per_night", {})
    total = property_data.get("total_rate", {})

    if not isinstance(nightly, dict) or not isinstance(total, dict):
        raise InvalidListingError("Invalid hotel pricing.")

    nightly_price = nightly.get("extracted_lowest")
    total_price = total.get("extracted_lowest")

    for price in (nightly_price, total_price):
        if type(price) not in (int, float) or price <= 0:
            raise InvalidListingError("Hotel prices must be finite and positive.")
        try:
            if not isfinite(price):
                raise InvalidListingError("Hotel prices must be finite and positive.")
        except OverflowError:
            raise InvalidListingError("Invalid hotel pricing.") from None

    name = property_data.get("name")
    if not isinstance(name, str) or not name.strip():
        raise InvalidListingError("Invalid hotel name.")

    hotel: Hotel = {
        "name": name,
        "price_per_night": float(nightly_price),
        "total_price": float(total_price),
        "check_in": parse_hotel_time(
            property_data.get("check_in_time", "3:00 PM")
        ),
        "check_out": parse_hotel_time(
            property_data.get("check_out_time", "10:00 AM")
        ),
        "check_in_date": check_in_date,
        "check_out_date": check_out_date,
        "adults": adults,
        "currency": currency,
    }

    rating = property_data.get("overall_rating")
    if type(rating) in (float, int) and 0 <= rating <= 5:
        hotel["rating"] = float(rating)

    reviews = property_data.get("reviews")
    if type(reviews) is int and reviews >= 0:
        hotel["reviews"] = reviews

    if isinstance(property_data.get("property_token"), str):
        hotel["property_token"] = property_data["property_token"]

    if safe_hotel_link(property_data.get("link")):
        hotel["link"] = property_data["link"]

    return hotel


def adapt_hotel_results(
    response: dict,
    check_in_date: str,
    check_out_date: str,
    adults: int = 1,
    currency: str = "AUD",
) -> list[Hotel]:
    """Convert Google Hotels search results into valid hotels."""

    hotels = []

    for property_data in response.get("properties", []):
        try:
            hotel = adapt_hotel_property(
                property_data,
                check_in_date,
                check_out_date,
                adults,
                currency,
            )
        except InvalidListingError:
            continue

        hotels.append(hotel)

    return hotels
