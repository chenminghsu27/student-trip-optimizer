from data_validator import validate_trips
from data import trips


def test_preserve_flight_metadata():
    """Ensure flight metadata survives data validation."""

    validated = validate_trips(trips)

    for original, result in zip(trips, validated, strict=True):
        for direction in ("outbound", "return"):
            for field in (
                "departure_airport",
                "arrival_airport",
                "duration",
                "stops",
            ):
                assert result[direction][field] == original[direction][field]


def test_validate_flight_without_metadata():
    """Ensure legacy flight data remains compatible."""

    raw_trips = [
        {
            "name": "Legacy Trip",
            "outbound": {
                "price": 100,
                "departure": "2026-11-10 07:00",
                "arrival": "2026-11-10 08:30",
            },
            "return": {
                "price": 100,
                "departure": "2026-11-13 21:00",
                "arrival": "2026-11-13 22:30",
            },
        }
    ]

    assert validate_trips(raw_trips) == raw_trips