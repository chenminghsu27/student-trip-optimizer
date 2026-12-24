import os
from json import JSONDecodeError

import requests

from provider_errors import ProviderError, ProviderResponseError, ProviderTimeoutError


SERPAPI_URL = "https://serpapi.com/search.json"


def search_serpapi(params: dict, result_keys: tuple[str, ...]) -> dict:
    """Return a validated search envelope without retaining raw exceptions."""
    provider = params["engine"]
    api_key = os.getenv("SERPAPI_API_KEY")
    if not api_key or not api_key.strip():
        raise ProviderError(provider, "missing_credentials")

    try:
        response = requests.get(
            SERPAPI_URL,
            params={**params, "api_key": api_key},
            timeout=30,
        )
        response.raise_for_status()
    except requests.exceptions.Timeout:
        failure = ProviderTimeoutError(provider, "timeout")
    except requests.exceptions.ConnectionError:
        failure = ProviderError(provider, "connection_failed")
    except requests.exceptions.HTTPError:
        failure = ProviderResponseError(provider, "http_error")
    except (
        requests.exceptions.TooManyRedirects,
        requests.exceptions.ChunkedEncodingError,
        requests.exceptions.ContentDecodingError,
    ):
        failure = ProviderResponseError(provider, "invalid_transport_response")
    else:
        try:
            data = response.json()
        except (requests.exceptions.JSONDecodeError, JSONDecodeError):
            failure = ProviderResponseError(provider, "malformed_json")
        else:
            return validate_response(data, provider, result_keys)

    raise failure


def validate_response(data: object, provider: str, result_keys: tuple[str, ...]) -> dict:
    if not isinstance(data, dict):
        raise ProviderResponseError(provider, "invalid_response")
    if "error" in data:
        raise ProviderResponseError(provider, "provider_error")
    if not any(key in data for key in result_keys):
        raise ProviderResponseError(provider, "missing_results")
    for key in result_keys:
        items = data.get(key, [])
        if not isinstance(items, list) or any(
            not isinstance(item, dict) for item in items
        ):
            raise ProviderResponseError(provider, "invalid_results")
    return data
