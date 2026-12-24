from datetime import date, timedelta
from unittest.mock import Mock

import pytest
import requests

from provider_errors import ProviderError, ProviderResponseError, ProviderTimeoutError
from serpapi_client import search_one_way_flights
from serpapi_hotels_client import search_hotels


SECRET = "fake-provider-secret"
UNSAFE_MESSAGE = f"private diagnostic https://example.invalid/?api_key={SECRET}"
DEPARTURE = (date.today() + timedelta(days=30)).isoformat()
RETURN = (date.today() + timedelta(days=33)).isoformat()


@pytest.fixture(params=["google_flights", "google_hotels"])
def search(request, monkeypatch):
    monkeypatch.setenv("SERPAPI_API_KEY", SECRET)
    if request.param == "google_flights":
        return request.param, "best_flights", lambda: search_one_way_flights("MEL", "SYD", DEPARTURE)
    return request.param, "properties", lambda: search_hotels("SYD", DEPARTURE, RETURN)


@pytest.fixture
def mocked_get(monkeypatch):
    get = Mock()
    monkeypatch.setattr("serpapi.requests.get", get)
    return get


@pytest.mark.parametrize(
    "failure, expected, reason",
    [
        (requests.ConnectTimeout, ProviderTimeoutError, "timeout"),
        (requests.ReadTimeout, ProviderTimeoutError, "timeout"),
        (requests.ConnectionError, ProviderError, "connection_failed"),
        (requests.HTTPError, ProviderResponseError, "http_error"),
        (requests.exceptions.JSONDecodeError, ProviderResponseError, "malformed_json"),
    ],
)
def test_provider_failures_are_sanitized(search, mocked_get, failure, expected, reason):
    provider, _, call = search
    response = mocked_get.return_value
    if failure is requests.HTTPError:
        response.raise_for_status.side_effect = failure(UNSAFE_MESSAGE)
    elif failure is requests.exceptions.JSONDecodeError:
        response.json.side_effect = failure(UNSAFE_MESSAGE, "invalid JSON", 0)
    else:
        mocked_get.side_effect = failure(UNSAFE_MESSAGE)

    with pytest.raises(expected) as caught:
        call()

    error = caught.value
    assert type(error) is expected
    assert error.provider == provider
    assert error.reason == reason
    assert SECRET not in str(error)
    assert "private diagnostic" not in str(error)
    assert error.__cause__ is None
    assert error.__context__ is None


@pytest.mark.parametrize("credential", [None, "", "   "])
def test_missing_credentials_skip_request(search, mocked_get, monkeypatch, credential):
    if credential is None:
        monkeypatch.delenv("SERPAPI_API_KEY")
    else:
        monkeypatch.setenv("SERPAPI_API_KEY", credential)
    with pytest.raises(ProviderError, match="missing_credentials"):
        search[2]()
    mocked_get.assert_not_called()


@pytest.mark.parametrize("payload", [None, [], {}, {"error": UNSAFE_MESSAGE}])
def test_invalid_envelopes(search, mocked_get, payload):
    mocked_get.return_value.json.return_value = payload
    with pytest.raises(ProviderResponseError) as caught:
        search[2]()
    assert SECRET not in str(caught.value)
    assert "private diagnostic" not in str(caught.value)


@pytest.mark.parametrize("items", [None, {}, "invalid", [None]])
def test_invalid_result_collections(search, mocked_get, items):
    _, key, call = search
    mocked_get.return_value.json.return_value = {key: items}
    with pytest.raises(ProviderResponseError, match="invalid_results"):
        call()


def test_empty_search_is_successful(search, mocked_get):
    _, key, call = search
    mocked_get.return_value.json.return_value = {key: []}
    assert call() == []


def test_unexpected_client_bug_is_not_a_provider_failure(search, mocked_get):
    mocked_get.side_effect = TypeError("unexpected bug")
    with pytest.raises(TypeError, match="unexpected bug"):
        search[2]()


def test_unexpected_json_bug_is_not_a_provider_failure(search, mocked_get):
    mocked_get.return_value.json.side_effect = ValueError("unexpected bug")
    with pytest.raises(ValueError, match="unexpected bug"):
        search[2]()


def test_unexpected_adapter_bug_is_not_silently_skipped(search, mocked_get, monkeypatch):
    provider, key, call = search
    adapter = (
        "serpapi_client.adapt_flight_offer"
        if provider == "google_flights"
        else "hotel_adapter.adapt_hotel_property"
    )
    monkeypatch.setattr(adapter, Mock(side_effect=ValueError("unexpected bug")))
    mocked_get.return_value.json.return_value = {key: [{}]}
    with pytest.raises(ValueError, match="unexpected bug"):
        call()


def test_unusable_listings_are_skipped(search, mocked_get):
    _, key, call = search
    mocked_get.return_value.json.return_value = {
        key: [{"type": "hotel", "rate_per_night": None}, {"type": "One way", "flights": [None]}]
    }
    assert call() == []
