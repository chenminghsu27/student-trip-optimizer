
import pytest

from flight_adapter import adapt_flight_offer


def make_valid_offer(price=193):
    """Create a valid one-way flight offer for testing."""
    return {
        "type": "One way",
        "price": price,
        "total_duration": 90,
        "flights": [
            {
                "departure_airport": {
                    "id": "MEL",
                    "time": "2026-11-10 08:15",
                },
                "arrival_airport": {
                    "id": "SYD",
                    "time": "2026-11-10 09:45",
                },
            }
        ],
    }


def test_adapt_one_way_flight():
    """Test converting a valid one-way flight."""
    offer = make_valid_offer()

    result = adapt_flight_offer(offer)

    assert result == {
        "price": 193.0,
        "departure": "2026-11-10 08:15",
        "arrival": "2026-11-10 09:45",
        "departure_airport": "MEL",
        "arrival_airport": "SYD",
        "duration": 90,
        "stops": 0,
        "segments": [{
            "departure_airport": "MEL", "departure": "2026-11-10 08:15",
            "arrival_airport": "SYD", "arrival": "2026-11-10 09:45",
        }],
    }


def test_direct_airline_metadata():
    offer = make_valid_offer()
    logo = "https://www.gstatic.com/flights/airline_logos/70px/QF.png"
    offer["flights"][0].update(
        airline="Qantas", flight_number="QF 400", airline_logo=logo, duration=90
    )
    assert adapt_flight_offer(offer)["segments"] == [{
        "airline": "Qantas", "flight_number": "QF 400", "airline_logo": logo,
        "departure_airport": "MEL", "departure": "2026-11-10 08:15",
        "arrival_airport": "SYD", "arrival": "2026-11-10 09:45", "duration": 90,
    }]


@pytest.mark.parametrize("second_airline", ["Qantas", "Jetstar"])
def test_ordered_overnight_connection(second_airline):
    offer = make_valid_offer()
    first = offer["flights"][0]
    first.update(airline="Qantas", flight_number="QF 1", duration=90)
    first["departure_airport"]["time"] = "2026-11-10 22:30"
    first["arrival_airport"] = {"id": "CBR", "time": "2026-11-11 00:00"}
    offer["flights"].append({
        "airline": second_airline, "flight_number": "JQ 2", "duration": 60,
        "departure_airport": {"id": "CBR", "time": "2026-11-11 01:00"},
        "arrival_airport": {"id": "SYD", "time": "2026-11-11 02:00"},
    })
    offer["total_duration"] = 210
    result = adapt_flight_offer(offer)
    assert result["duration"] == 210
    assert result["stops"] == 1
    assert [segment["airline"] for segment in result["segments"]] == ["Qantas", second_airline]
    assert [segment["flight_number"] for segment in result["segments"]] == ["QF 1", "JQ 2"]
    assert result["segments"][0]["arrival"] == "2026-11-11 00:00"
    assert result["segments"][1]["departure"] == "2026-11-11 01:00"
    assert all("airline_logo" not in segment for segment in result["segments"])


@pytest.mark.parametrize("field, value", [
    ("airline", None), ("flight_number", " "), ("duration", True),
    ("airline_logo", "javascript:alert(1)"),
    ("airline_logo", "https://user:pass@www.gstatic.com/flights/airline_logos/70px/QF.png"),
    ("airline_logo", "https://www.gstatic.com/flights/airline_logos/70px/QF.png?api_key=fake"),
])
def test_invalid_optional_fields_are_omitted(field, value):
    offer = make_valid_offer()
    offer["flights"][0][field] = value
    assert field not in adapt_flight_offer(offer)["segments"][0]


def test_reject_round_trip_offer():
    """Test rejecting round-trip prices."""
    offer = make_valid_offer()
    offer["type"] = "Round trip"

    with pytest.raises(ValueError):
        adapt_flight_offer(offer)


def test_reject_empty_flights():
    """Test rejecting an offer without flight segments."""
    offer = make_valid_offer()
    offer["flights"] = []

    with pytest.raises(ValueError):
        adapt_flight_offer(offer)


@pytest.mark.parametrize(
    "price",
    [-50, "invalid", None, True, float("nan"), float("inf")],
)
def test_reject_invalid_prices(price):
    """Test rejecting invalid, negative, and non-finite prices."""
    offer = make_valid_offer(price=price)

    with pytest.raises(ValueError):
        adapt_flight_offer(offer)


def test_adapt_connecting_flight():
    """Test using the first departure and final arrival for connections."""
    offer = {
        "type": "One way",
        "price": 250,
        "total_duration": 240,
        "flights": [
            {
                "departure_airport": {
                    "id": "MEL",
                    "time": "2026-11-10 08:00",
                },
                "arrival_airport": {
                    "id": "CBR",
                    "time": "2026-11-10 09:00",
                },
            },
            {
                "departure_airport": {
                    "id": "CBR",
                    "time": "2026-11-10 10:00",
                },
                "arrival_airport": {
                    "id": "SYD",
                    "time": "2026-11-10 12:00",
                },
            },
        ],
    }

    result = adapt_flight_offer(offer)

    assert result == {
        "price": 250.0,
        "departure": "2026-11-10 08:00",
        "arrival": "2026-11-10 12:00",
        "departure_airport": "MEL",
        "arrival_airport": "SYD",
        "duration": 240,
        "stops": 1,
        "segments": [
            {
                "departure_airport": "MEL", "departure": "2026-11-10 08:00",
                "arrival_airport": "CBR", "arrival": "2026-11-10 09:00",
            },
            {
                "departure_airport": "CBR", "departure": "2026-11-10 10:00",
                "arrival_airport": "SYD", "arrival": "2026-11-10 12:00",
            },
        ],
    }


@pytest.mark.parametrize(
    "departure, arrival",
    [
        ("invalid", "2026-11-10 09:45"),
        ("2026-11-10 08:15", "invalid"),
        ("2026-11-10 10:00", "2026-11-10 09:00"),
        ("2026-11-10 08:15", "2026-11-10 08:15"),
    ],
)
def test_reject_invalid_flight_times(departure, arrival):
    """Test rejecting malformed or chronologically invalid times."""
    offer = make_valid_offer()
    offer["flights"][0]["departure_airport"]["time"] = departure
    offer["flights"][0]["arrival_airport"]["time"] = arrival

    with pytest.raises(ValueError):
        adapt_flight_offer(offer)


def test_reject_missing_departure_time():
    """Test rejecting missing departure information."""
    offer = make_valid_offer()
    del offer["flights"][0]["departure_airport"]["time"]

    with pytest.raises(ValueError):
        adapt_flight_offer(offer)


def test_reject_missing_price():
    """Test rejecting an offer without a price."""
    offer = make_valid_offer()
    del offer["price"]

    with pytest.raises(ValueError):
        adapt_flight_offer(offer)
def test_adapt_flight_without_optional_metadata():
    """Test compatibility when optional metadata is missing."""
    offer = make_valid_offer()

    del offer["total_duration"]
    del offer["flights"][0]["departure_airport"]["id"]
    del offer["flights"][0]["arrival_airport"]["id"]

    result = adapt_flight_offer(offer)

    assert result == {
        "price": 193.0,
        "departure": "2026-11-10 08:15",
        "arrival": "2026-11-10 09:45",
        "stops": 0,
        "segments": [{
            "departure": "2026-11-10 08:15", "arrival": "2026-11-10 09:45",
        }],
    }


@pytest.mark.parametrize(
    "duration",
    [None, 0, -90, "90", True, 90.5],
)
def test_ignore_invalid_duration(duration):
    """Test ignoring invalid optional duration values."""
    offer = make_valid_offer()
    offer["total_duration"] = duration

    result = adapt_flight_offer(offer)

    assert "duration" not in result
