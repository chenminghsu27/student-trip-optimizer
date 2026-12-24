
from datetime import date

from dotenv import load_dotenv

from flight_adapter import adapt_flight_offer
from models import Flight
from provider_errors import InvalidListingError
from serpapi import search_serpapi


load_dotenv()


def search_one_way_flights(
    departure_id: str,
    arrival_id: str,
    outbound_date: str,
) -> list[Flight]:
    """Search one-way Google Flights offers through SerpApi.

    Args:
        departure_id: Origin airport IATA code, e.g. MEL.
        arrival_id: Destination airport IATA code, e.g. SYD.
        outbound_date: Flight date in YYYY-MM-DD format.

    Returns:
        A list of flights in the application's internal format.

    Raises:
        ValueError: If the search parameters are invalid.
        ProviderError: If the API key is missing or the API request fails.
    """
    if (
        len(departure_id) != 3
        or not departure_id.isalpha()
        or len(arrival_id) != 3
        or not arrival_id.isalpha()
    ):
        raise ValueError("Airport codes must contain three letters")

    departure_id = departure_id.upper()
    arrival_id = arrival_id.upper()

    if departure_id == arrival_id:
        raise ValueError("Origin and destination must be different")

    try:
        flight_date = date.fromisoformat(outbound_date)
    except (TypeError, ValueError) as exc:
        raise ValueError("Invalid outbound date") from exc

    if flight_date < date.today():
        raise ValueError("Outbound date cannot be in the past")

    params = {
        "engine": "google_flights",
        "type": "2",
        "departure_id": departure_id,
        "arrival_id": arrival_id,
        "outbound_date": outbound_date,
        "currency": "AUD",
        "gl": "au",
        "hl": "en",
    }

    data = search_serpapi(params, ("best_flights", "other_flights"))

    offers = data.get("best_flights", []) + data.get("other_flights", [])

    flights = []

    for offer in offers:
        try:
            flights.append(adapt_flight_offer(offer))
        except InvalidListingError:
            continue

    return flights
