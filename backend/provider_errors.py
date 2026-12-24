class ProviderError(Exception):
    """An expected provider failure with application-defined diagnostics."""

    def __init__(self, provider: str, reason: str):
        self.provider = provider
        self.reason = reason
        super().__init__(f"{provider}: {reason}")


class ProviderTimeoutError(ProviderError):
    """The provider did not respond within the request timeout."""


class ProviderResponseError(ProviderError):
    """The provider returned an HTTP error or an unusable response."""


class InvalidListingError(ValueError):
    """A single unusable listing in an otherwise valid provider response."""
