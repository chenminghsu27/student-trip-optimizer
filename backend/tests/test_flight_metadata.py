from datetime import datetime, timedelta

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
                "segments",
            ):
                assert result[direction][field] == original[direction][field]


def test_demo_segments_match_direct_flights():
    airlines = set()
    logo_options = set()
    for trip in trips:
        for direction in ("outbound", "return"):
            flight = trip[direction]
            assert len(flight["segments"]) == flight["stops"] + 1 == 1
            segment = flight["segments"][0]
            for field in ("departure_airport", "arrival_airport", "departure", "arrival", "duration"):
                assert segment[field] == flight[field]
            elapsed = datetime.fromisoformat(segment["arrival"]) - datetime.fromisoformat(segment["departure"])
            assert elapsed == timedelta(minutes=segment["duration"])
            assert segment["flight_number"]
            airlines.add(segment["airline"])
            logo_options.add("airline_logo" in segment)

    assert len(airlines) > 1
    assert logo_options == {True, False}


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
