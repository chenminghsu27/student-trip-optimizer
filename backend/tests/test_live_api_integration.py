
"""Integration tests for live flight and hotel recommendations."""

from datetime import date, timedelta
from unittest.mock import Mock, call, patch

import pytest
import requests
from fastapi.testclient import TestClient

from api import app
from provider_errors import ProviderError, ProviderTimeoutError


client = TestClient(app)

DEPARTURE_DATE = date.today() + timedelta(days=30)
RETURN_DATE = DEPARTURE_DATE + timedelta(days=3)


def make_preferences():
    """Create a valid Live Mode search request."""
    return {
        "search_mode": "live",
        "origin": "MEL",
        "destination": "SYD",
        "departure_date": DEPARTURE_DATE.isoformat(),
        "return_date": RETURN_DATE.isoformat(),
        "adults": 1,
        "max_budget": 1500,
        "earliest_departure": "07:00",
        "latest_arrival": "23:00",
        "allow_overnight_flights": False,
        "travel_style": "balanced",
    }


def make_flight(price, day, departure_time, arrival_time):
    """Create a normalized flight."""
    return {
        "price": float(price),
        "departure": f"{day} {departure_time}",
        "arrival": f"{day} {arrival_time}",
    }


def make_hotel():
    """Create a normalized Google Hotels result."""
    return {
        "name": "Test Sydney Hotel",
        "price_per_night": 100.0,
        "total_price": 300.0,
        "check_in": "15:00",
        "check_out": "10:00",
        "check_in_date": DEPARTURE_DATE.isoformat(),
        "check_out_date": RETURN_DATE.isoformat(),
        "adults": 1,
        "currency": "AUD",
    }


def mock_flight_search(origin, destination, travel_date):
    """Return different flights for outbound and return searches."""
    if origin == "MEL" and destination == "SYD":
        return [
            make_flight(
                150, travel_date, "08:00", "09:30"
            )
        ]

    if origin == "SYD" and destination == "MEL":
        return [
            make_flight(
                120, travel_date, "18:00", "19:30"
            )
        ]

    return []


@patch("api.search_hotels")
@patch("api.search_one_way_flights")
def test_live_recommendations_success(mock_flights, mock_hotels):
    """Test the complete live recommendation pipeline."""

    mock_flights.side_effect = mock_flight_search
    mock_hotels.return_value = [make_hotel()]

    response = client.post(
        "/recommendations",
        json=make_preferences(),
    )

    assert response.status_code == 200, response.text

    body = response.json()

    assert body["status"] == "success"
    assert body["meta"]["filtered_count"] >= 1
    assert body["meta"]["pareto_count"] >= 1

    assert "best_balance" in body["data"]["recommendations"]

    best = body["data"]["recommendations"]["best_balance"]

    assert best["total_price"] == 270.0
    assert best["hotel_cost"] == 300.0
    assert best["total_trip_cost"] == 570.0

    assert mock_flights.call_args_list == [
        call("MEL", "SYD", DEPARTURE_DATE.isoformat()),
        call("SYD", "MEL", RETURN_DATE.isoformat()),
    ]
    mock_hotels.assert_called_once_with(
        destination="SYD",
        check_in_date=DEPARTURE_DATE.isoformat(),
        check_out_date=RETURN_DATE.isoformat(),
        adults=1,
        max_results=20,
    )


@patch("api.search_hotels")
@patch("api.search_one_way_flights")
def test_live_segments_preserve_recommendations(mock_flights, mock_hotels):
    mock_hotels.return_value = [make_hotel()]
    mock_flights.side_effect = mock_flight_search
    legacy = client.post("/recommendations", json=make_preferences()).json()

    def with_segments(*args):
        flights = mock_flight_search(*args)
        for flight in flights:
            flight["segments"] = [{
                "airline": "Test Airline", "flight_number": "TA 123",
                "departure": flight["departure"], "arrival": flight["arrival"],
                "duration": 90,
            }]
        return flights

    mock_flights.side_effect = with_segments
    response = client.post("/recommendations", json=make_preferences())
    assert response.status_code == 200
    body = response.json()
    assert body["meta"] == legacy["meta"]
    for group, entries in body["data"].items():
        trips = entries.values() if group == "recommendations" else entries
        for trip in trips:
            for direction in ("outbound", "return"):
                flight = trip[direction]
                assert flight.pop("segments") == [{
                    "airline": "Test Airline", "flight_number": "TA 123",
                    "departure": flight["departure"], "arrival": flight["arrival"],
                    "duration": 90,
                }]
    assert body == legacy


def assert_empty_success(response):
    assert response.status_code == 200
    assert response.json() == {
        "status": "success",
        "data": {
            "recommendations": {},
            "pareto_trips": [],
            "top_50_trips": [],
        },
        "meta": {"filtered_count": 0, "pareto_count": 0},
    }


@patch("api.search_hotels")
@patch("api.search_one_way_flights")
def test_live_no_outbound_flights(mock_flights, mock_hotels):
    mock_flights.return_value = []

    assert_empty_success(client.post("/recommendations", json=make_preferences()))
    mock_flights.assert_called_once_with("MEL", "SYD", DEPARTURE_DATE.isoformat())
    mock_hotels.assert_not_called()


@patch("api.search_hotels")
@patch("api.search_one_way_flights")
def test_live_no_return_flights(mock_flights, mock_hotels):
    mock_flights.side_effect = [
        mock_flight_search("MEL", "SYD", DEPARTURE_DATE.isoformat()),
        [],
    ]

    assert_empty_success(client.post("/recommendations", json=make_preferences()))
    assert mock_flights.call_count == 2
    mock_hotels.assert_not_called()


@patch("api.search_hotels")
@patch("api.search_one_way_flights")
def test_live_no_valid_pairs(mock_flights, mock_hotels):
    mock_flights.side_effect = [
        [make_flight(150, RETURN_DATE, "08:00", "09:30")],
        [make_flight(120, RETURN_DATE, "09:30", "11:00")],
    ]

    assert_empty_success(client.post("/recommendations", json=make_preferences()))
    assert mock_flights.call_count == 2
    mock_hotels.assert_not_called()


@patch("api.search_hotels")
@patch("api.search_one_way_flights")
def test_live_no_hotels(mock_flights, mock_hotels):
    mock_flights.side_effect = mock_flight_search
    mock_hotels.return_value = []

    response = client.post(
        "/recommendations",
        json=make_preferences(),
    )

    assert_empty_success(response)
    mock_hotels.assert_called_once()


@patch("api.search_hotels")
@patch("api.search_one_way_flights")
def test_live_external_service_error(mock_flights, mock_hotels):
    """Map external search failures to HTTP 502."""

    mock_flights.side_effect = ProviderError("google_flights", "connection_failed")

    response = client.post(
        "/recommendations",
        json=make_preferences(),
    )

    assert response.status_code == 502
    assert "temporarily unavailable" in response.json()["detail"]
    assert mock_flights.call_count == 1
    mock_hotels.assert_not_called()


@pytest.mark.parametrize(
    "failure, expected_status",
    [
        (ProviderError("google_flights", "connection_failed"), 502),
        (ProviderTimeoutError("google_flights", "timeout"), 504),
    ],
)
@patch("api.search_hotels")
@patch("api.search_one_way_flights")
def test_live_return_failure_skips_hotels(mock_flights, mock_hotels, failure, expected_status):
    mock_flights.side_effect = [
        mock_flight_search("MEL", "SYD", DEPARTURE_DATE.isoformat()),
        failure,
    ]

    response = client.post("/recommendations", json=make_preferences())
    assert response.status_code == expected_status
    assert isinstance(response.json()["detail"], str)
    mock_hotels.assert_not_called()


@pytest.mark.parametrize("provider", ["google_flights", "google_hotels"])
@pytest.mark.parametrize(
    "failure, expected_status, reason",
    [
        ("timeout", 504, "timeout"),
        ("http", 502, "http_error"),
        ("connection", 502, "connection_failed"),
        ("json", 502, "malformed_json"),
        ("error", 502, "provider_error"),
        ("invalid", 502, "invalid_response"),
        ("credentials", 502, "missing_credentials"),
        ("bug", 500, None),
        ("value_bug", 500, None),
    ],
)
def test_live_provider_errors_are_safe(
    monkeypatch, caplog, provider, failure, expected_status, reason
):
    secret = "fake-secret-for-regression"
    unsafe = f"raw provider diagnostic https://example.invalid/?api_key={secret}"
    monkeypatch.setenv("SERPAPI_API_KEY", secret)
    if provider == "google_hotels":
        monkeypatch.setattr("api.search_one_way_flights", mock_flight_search)

    get = Mock()
    monkeypatch.setattr("serpapi.requests.get", get)
    response = get.return_value
    if failure == "timeout":
        get.side_effect = requests.ConnectTimeout(unsafe)
    elif failure == "http":
        response.raise_for_status.side_effect = requests.HTTPError(unsafe)
    elif failure == "connection":
        get.side_effect = requests.ConnectionError(unsafe)
    elif failure == "json":
        response.json.side_effect = requests.exceptions.JSONDecodeError(unsafe, "bad", 0)
    elif failure == "error":
        response.json.return_value = {"error": unsafe}
    elif failure == "invalid":
        response.json.return_value = [unsafe]
    elif failure == "credentials":
        monkeypatch.delenv("SERPAPI_API_KEY")
    elif failure == "bug":
        get.side_effect = RuntimeError(unsafe)
    else:
        get.side_effect = ValueError(unsafe)

    result = client.post("/recommendations", json=make_preferences())
    assert result.status_code == expected_status
    assert isinstance(result.json()["detail"], str)
    assert secret not in result.text + caplog.text
    assert "raw provider diagnostic" not in result.text + caplog.text
    assert "api_key=" not in result.text + caplog.text
    assert all(record.exc_info is None for record in caplog.records)
    if reason:
        assert f"provider={provider} reason={reason}" in caplog.text
    else:
        assert result.json() == {"detail": "Internal server error."}
    if failure == "credentials":
        get.assert_not_called()
    else:
        assert get.call_args.kwargs["params"]["engine"] == provider


def test_live_rejects_multiple_travellers():
    """Reject unsupported multi-traveller flight searches."""

    preferences = make_preferences()
    preferences["adults"] = 2

    response = client.post(
        "/recommendations",
        json=preferences,
    )

    assert response.status_code == 400
    assert "one traveller" in response.json()["detail"]


def test_live_rejects_past_departure_date():
    """Reject live searches for dates in the past."""

    preferences = make_preferences()
    preferences["departure_date"] = (
        date.today() - timedelta(days=2)
    ).isoformat()

    preferences["return_date"] = (
        date.today() + timedelta(days=1)
    ).isoformat()

    response = client.post(
        "/recommendations",
        json=preferences,
    )

    assert response.status_code == 400
    assert "cannot be in the past" in response.json()["detail"]
