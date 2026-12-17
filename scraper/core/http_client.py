"""HTTP client for the MLB Stats API with retry logic."""

import logging
import random
import time

import requests
from requests.adapters import HTTPAdapter
from requests.exceptions import ConnectionError, HTTPError, Timeout

from .config import settings

logger = logging.getLogger(__name__)

# HTTP statuses worth retrying: rate limiting and transient server errors.
_RETRYABLE_STATUS_CODES = frozenset({429, 500, 502, 503, 504})


class MLBHttpClient:
    """Thin wrapper around requests.Session with bounded retry logic."""

    def __init__(self) -> None:
        self._session = requests.Session()
        self._session.headers.update({"User-Agent": settings.http_user_agent})
        adapter = HTTPAdapter(pool_connections=20, pool_maxsize=20)
        self._session.mount("http://", adapter)
        self._session.mount("https://", adapter)

    def _backoff_delay(self, attempt: int) -> float:
        """Return the deterministic backoff delay for a 1-based *attempt*."""
        delay = settings.retry_delay_seconds * (settings.retry_backoff_factor ** (attempt - 1))
        return min(delay, settings.retry_max_delay_seconds)

    @staticmethod
    def _parse_retry_after(response: requests.Response) -> float:
        """Return the Retry-After header in seconds, or 0 when absent/invalid."""
        try:
            return max(0.0, float(str(response.headers.get("Retry-After", 0))))
        except (TypeError, ValueError):
            return 0.0

    def _sleep_delay(self, attempt: int, response: requests.Response | None = None) -> float:
        """Combine exponential backoff with Retry-After plus a small jitter."""
        delay = self._backoff_delay(attempt)
        if response is not None:
            delay = max(delay, self._parse_retry_after(response))
        return delay + random.uniform(0, 1.0)

    def get_json(self, url: str, max_retries: int | None = None) -> dict:
        """Fetch JSON from *url*, retrying transient failures with backoff.

        Client errors (4xx except 429) fail fast without retrying.
        Timeouts, connection errors, 429 and 5xx are retried up to
        *max_retries* attempts (defaults to settings.retry_max_attempts).

        Raises:
            RuntimeError: if all retry attempts are exhausted or the
                response is a non-retryable client error.
        """
        max_attempts = max_retries if max_retries is not None else settings.retry_max_attempts
        last_exc: Exception | None = None

        for attempt in range(1, max_attempts + 1):
            try:
                response = self._session.get(url, timeout=settings.http_timeout_seconds)
            except (Timeout, ConnectionError) as exc:
                last_exc = exc
                logger.warning(
                    "Attempt %d/%d failed for %s: %s",
                    attempt,
                    max_attempts,
                    url,
                    exc,
                )
            except requests.exceptions.RequestException as exc:
                last_exc = exc
                logger.warning(
                    "Attempt %d/%d failed for %s: %s",
                    attempt,
                    max_attempts,
                    url,
                    exc,
                )
            else:
                if response.status_code in _RETRYABLE_STATUS_CODES:
                    last_exc = HTTPError(f"{response.status_code} Server Error for {url}")
                    delay = self._sleep_delay(attempt, response)
                    logger.warning(
                        "Attempt %d/%d got status %d for %s, retrying in %.1fs",
                        attempt,
                        max_attempts,
                        response.status_code,
                        url,
                        delay,
                    )
                    if attempt < max_attempts:
                        time.sleep(delay)
                    continue
                if 400 <= response.status_code < 500:
                    try:
                        response.raise_for_status()
                    except HTTPError as exc:
                        raise RuntimeError(f"Request failed for {url}: {exc}") from exc
                try:
                    return response.json()  # type: ignore[no-any-return]
                except ValueError as exc:
                    last_exc = exc
                    logger.warning(
                        "Attempt %d/%d got invalid JSON for %s: %s",
                        attempt,
                        max_attempts,
                        url,
                        exc,
                    )

            if attempt < max_attempts:
                time.sleep(self._sleep_delay(attempt))

        raise RuntimeError(f"All {max_attempts} attempts exhausted for {url}") from last_exc


# Module-level singleton — scrapers import this directly.
http_client = MLBHttpClient()
