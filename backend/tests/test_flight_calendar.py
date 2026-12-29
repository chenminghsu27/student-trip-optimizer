from datetime import date, timedelta
from unittest.mock import patch

import pytest
from fastapi.testclient import TestClient

from api import app
from provider_errors import ProviderError, ProviderTimeoutError


client = TestClient(app)
start = date.today() + timedelta(days=30)
window = {
    "available_from": start.isoformat(),
    "available_until": (start + timedelta(days=13)).isoformat(),
    "trip_days": 4,
}
route = {"origin": "MEL", "destination": "SYD", "search_mode": "live"}


def preferences():
    return {
        **route,
        "departure_date": (start + timedelta(days=10)).isoformat(),
        "return_date": window["available_until"],
        "availability": window,
        "max_budget": 500,
        "earliest_departure": "00:00",
        "latest_arrival": "23:59",
        "allow_overnight_flights": True,
        "travel_style": "balanced",
    }


@pytest.mark.parametrize("days, duration, count", [(2, 2, 1), (14, 2, 13), (14, 4, 11), (14, 14, 1)])
def test_inclusive_demo_window(days, duration, count):
    end = (start + timedelta(days=days - 1)).isoformat()
    payload = {**route, **window, "search_mode": "demo", "available_until": end, "trip_days": duration}
    with patch("flight_calendar.search_serpapi") as provider:
        response = client.post("/calendar", json=payload)
        assert response.status_code == 200
        assert response.json() == client.post("/calendar", json=payload).json()
        provider.assert_not_called()
    pairs = response.json()["candidates"]
    assert len(pairs) == count
    assert pairs[0]["departure_date"] == start.isoformat()
    assert pairs[-1]["return_date"] == end
    assert all(
        (date.fromisoformat(pair["return_date"]) - date.fromisoformat(pair["departure_date"])).days
        == duration - 1 for pair in pairs
    )


@pytest.mark.parametrize("changes", [
    {"available_until": (start + timedelta(days=14)).isoformat()},
    {"available_until": start.isoformat()},
    {"available_until": (start - timedelta(days=1)).isoformat()},
    {"available_from": "invalid"},
    {"available_from": (date.today() - timedelta(days=1)).isoformat()},
    {"trip_days": 1}, {"trip_days": 15}, {"trip_days": 2.5}, {"trip_days": True},
    {"trip_days": 4, "available_until": (start + timedelta(days=2)).isoformat()},
    {"destination": "MEL"}, {"origin": "LAX"},
])
def test_invalid_calendar_skips_provider(changes):
    with patch("flight_calendar.search_serpapi") as provider:
        assert client.post("/calendar", json={**route, **window, **changes}).status_code == 422
        provider.assert_not_called()


@patch("flight_calendar.search_serpapi")
def test_calendar_one_request_and_normalization(provider):
    valid = {"outbound_date": start.isoformat(), "return_date": (start + timedelta(days=3)).isoformat()}
    provider.return_value = {"prices": [
        {**valid, "price": 250}, {**valid, "price": 180}, {**valid, "price": None},
        {**valid, "return_date": window["available_until"], "price": 1},
        {"outbound_date": window["available_until"], "return_date": window["available_until"], "price": 1},
        {**valid, "outbound_date": [], "price": 1},
        {**valid, "price": True}, {**valid, "price": -1}, {**valid, "price": float("nan")},
    ]}
    response = client.post("/calendar", json={**route, **window})
    assert response.status_code == 200
    assert response.json()["currency"] == "AUD"
    pairs = response.json()["candidates"]
    assert [pair["price"] for pair in pairs] == [180] + [None] * 10
    provider.assert_called_once_with({
        "engine": "google_flights_calendar", "departure_id": "MEL", "arrival_id": "SYD",
        "type": "1", "currency": "AUD", "gl": "au", "hl": "en",
        "date_range_start": start.isoformat(), "date_range_end": (start + timedelta(days=10)).isoformat(),
        "round_trip_days": 3,
    }, ("prices",))


@patch("flight_calendar.search_serpapi", return_value={"prices": []})
def test_empty_calendar(provider):
    response = client.post("/calendar", json={**route, **window})
    assert response.status_code == 200
    assert all(pair["price"] is None for pair in response.json()["candidates"])
    provider.assert_called_once()


@pytest.mark.parametrize("failure, status", [
    (ProviderError("calendar", "connection_failed"), 502),
    (ProviderTimeoutError("calendar", "timeout"), 504),
    (RuntimeError("private diagnostic"), 500),
])
def test_calendar_failure_has_no_fallback(failure, status):
    with patch("flight_calendar.search_serpapi", side_effect=failure) as provider, \
         patch("api.search_one_way_flights") as flights, patch("api.search_hotels") as hotels:
        response = client.post("/calendar", json={**route, **window})
        assert response.status_code == status
        assert "private diagnostic" not in response.text
        provider.assert_called_once()
        flights.assert_not_called()
        hotels.assert_not_called()


@patch("api.search_hotels")
@patch("api.search_one_way_flights")
def test_overnight_return_outside_window_skips_hotels(flights, hotels):
    payload = preferences()
    departure, returning = payload["departure_date"], payload["return_date"]
    flights.side_effect = [
        [{"departure": departure + " 08:00", "arrival": departure + " 09:30", "price": 75}],
        [{"departure": returning + " 23:00", "arrival": (start + timedelta(days=14)).isoformat() + " 00:30", "price": 75}],
    ]
    response = client.post("/recommendations", json=payload)
    assert response.status_code == 200
    assert response.json()["data"]["top_50_trips"] == []
    assert flights.call_count == 2
    hotels.assert_not_called()


@patch("api.search_one_way_flights")
def test_selected_pair_must_fit_before_search(flights):
    payload = preferences()
    payload["departure_date"] = start.isoformat()
    assert client.post("/recommendations", json=payload).status_code == 422
    flights.assert_not_called()


def test_demo_selected_dates_keep_original_exact_fixtures():
    payload = {**preferences(), "search_mode": "demo"}
    result = client.post("/recommendations", json=payload).json()
    assert result["data"]["top_50_trips"]
    for trip in result["data"]["top_50_trips"]:
        assert trip["outbound"]["departure"].startswith(payload["departure_date"])
        assert trip["return"]["arrival"].startswith(payload["return_date"])
        assert trip["return"]["segments"][0]["arrival"] == trip["return"]["arrival"]
    exact = {**payload, "departure_date": "2026-11-10", "return_date": "2026-11-13"}
    del exact["availability"]
    response = client.post("/recommendations", json=exact)
    assert response.status_code == 200
    assert response.json()["data"]["recommendations"]["best_balance"]["outbound"]["departure"].startswith("2026-11-10")
