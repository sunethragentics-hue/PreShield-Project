"""Telemetry transport client abstraction for dispatching Canonical Observations."""

from abc import ABC, abstractmethod
import json
from typing import Any
import httpx
from backend.app.models.observation import Observation


# --- Telemetry Exception Hierarchy ---


class TelemetryError(Exception):
    """Base exception for telemetry dispatch errors."""

    pass


class TelemetryConnectionError(TelemetryError):
    """Raised when the backend API is unreachable or connection is refused."""

    pass


class TelemetryTimeoutError(TelemetryError):
    """Raised when the HTTP request to the backend times out."""

    pass


class TelemetryConflictError(TelemetryError):
    """Raised when the backend returns HTTP 409 Conflict (e.g. duplicate observation ID)."""

    pass


class TelemetryValidationError(TelemetryError):
    """Raised when the backend rejects payload with HTTP 422 Unprocessable Content."""

    pass


class TelemetryHttpError(TelemetryError):
    """Raised when the backend returns unexpected HTTP error status codes."""

    def __init__(self, message: str, status_code: int) -> None:
        super().__init__(message)
        self.status_code = status_code


class TelemetryResponseError(TelemetryError):
    """Raised when the backend response is malformed or not valid JSON."""

    pass


# --- Client Interfaces & Implementations ---


class TelemetryClient(ABC):
    """Abstract client interface for transmitting Canonical Observations."""

    @abstractmethod
    def send_batch(self, observations: list[Observation]) -> Any:
        """Transmit a batch of canonical observations to the destination."""
        pass

    def send(self, observations: list[Observation]) -> Any:
        """Alias for send_batch for compatibility."""
        return self.send_batch(observations)


class ConsoleTelemetryClient(TelemetryClient):
    """Prints canonical observations formatted as readable JSON to standard output."""

    def send_batch(self, observations: list[Observation]) -> None:
        for obs in observations:
            print(json.dumps(obs.model_dump(mode="json"), indent=2))


class HttpTelemetryClient(TelemetryClient):
    """HTTP client transmitting canonical observations to PRE-SHIELD REST API."""

    def __init__(
        self,
        base_url: str = "http://127.0.0.1:8000",
        timeout: float = 10.0,
        client: httpx.Client | None = None,
    ) -> None:
        """Initialize HTTP client.

        Args:
            base_url: Backend root URL (e.g., http://127.0.0.1:8000).
            timeout: Request timeout duration in seconds.
            client: Optional injected httpx.Client instance for testing or connection pooling.
        """
        self.base_url = base_url.rstrip("/")
        self.endpoint_url = f"{self.base_url}/api/v1/observations/batch"
        self.timeout = timeout
        self._injected_client = client

    def send_batch(self, observations: list[Observation]) -> dict[str, Any]:
        """Send a batch of canonical observations to POST /api/v1/observations/batch.

        Args:
            observations: List of validated canonical Observation instances.

        Returns:
            Dictionary containing accepted response status and observation IDs.

        Raises:
            TelemetryTimeoutError: If the request exceeds timeout.
            TelemetryConnectionError: If connection cannot be established.
            TelemetryConflictError: If duplicate observation ID is rejected (HTTP 409).
            TelemetryValidationError: If observation fails validation (HTTP 422).
            TelemetryHttpError: If another HTTP status code is received.
            TelemetryResponseError: If response body is malformed.
        """
        payload = {"observations": [obs.model_dump(mode="json") for obs in observations]}

        def _execute_request(http_client: httpx.Client) -> httpx.Response:
            kwargs: dict[str, Any] = {
                "json": payload,
                "headers": {"Content-Type": "application/json"},
            }
            if "TestClient" not in type(http_client).__name__:
                kwargs["timeout"] = self.timeout
            return http_client.post(self.endpoint_url, **kwargs)

        try:
            if self._injected_client is not None:
                response = _execute_request(self._injected_client)
            else:
                with httpx.Client() as client:
                    response = _execute_request(client)

        except httpx.TimeoutException as exc:
            raise TelemetryTimeoutError(
                f"Request to {self.endpoint_url} timed out after {self.timeout}s."
            ) from exc
        except (httpx.ConnectError, httpx.NetworkError) as exc:
            raise TelemetryConnectionError(
                f"Failed to connect to backend at {self.endpoint_url}: {exc}"
            ) from exc
        except httpx.RequestError as exc:
            raise TelemetryConnectionError(
                f"Transport error communicating with {self.endpoint_url}: {exc}"
            ) from exc

        # Handle specific response status codes
        if response.status_code == 201:
            try:
                data = response.json()
                if not isinstance(data, dict):
                    raise TelemetryResponseError("Expected JSON object in response body.")
                return data
            except json.JSONDecodeError as exc:
                raise TelemetryResponseError("Malformed JSON returned by backend.") from exc

        if response.status_code == 409:
            raise TelemetryConflictError(
                f"Duplicate observation conflict (HTTP 409): {response.text}"
            )

        if response.status_code == 422:
            raise TelemetryValidationError(
                f"Observation schema validation error (HTTP 422): {response.text}"
            )

        raise TelemetryHttpError(
            f"Unexpected HTTP {response.status_code} error: {response.text}",
            status_code=response.status_code,
        )
