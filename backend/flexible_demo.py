from copy import deepcopy
from datetime import date, datetime

from data import trips


def demo_itineraries(departure: date, returning: date) -> list[dict]:
    """Shift the existing simulated schedules, including overnight arrivals."""
    itineraries = deepcopy(trips)
    for trip in itineraries:
        for direction, day in (("outbound", departure), ("return", returning)):
            flight = trip[direction]
            offset = day - datetime.fromisoformat(flight["departure"]).date()
            for record in [flight, *flight.get("segments", [])]:
                for field in ("departure", "arrival"):
                    timestamp = datetime.fromisoformat(record[field]) + offset
                    record[field] = timestamp.strftime("%Y-%m-%d %H:%M")
    return itineraries
