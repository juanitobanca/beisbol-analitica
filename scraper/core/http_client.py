"""HTTP client for the MLB Stats API with retry logic."""

import logging
import random
import time

import requests

from .config import settings

logger = logging.getLogger(__name__)

# Client errors that are transient by definition and worth retrying.
# Every other 4xx fails fast; 5xx always goes through the retry path below.
RETRYABLE_STATUS_CODES = frozenset({408, 425, 429})

# Upper bound for a single wait between retries.
RETRY_MAX_DELAY_SECONDS = 60.0


class MLBHttpClient:
    """Thin wrapper around requests.Session with bounded retry logic."""

    def __init__(self) -> None:
        self._session = requests.Session()
        self._session.headers.update({"User-Agent": settings.user_agent})

    def get_json(self, url: str, max_retries: int = 10) -> dict:
        """Fetch JSON from *url*, retrying up to *max_retries* times on failure.

        Client errors (4xx except 429) fail fast without retrying.

        Raises:
            RuntimeError: if all retry attempts are exhausted, or the
                response is a non-retryable client error.
        """
        last_exc: Exception | None = None

        for attempt in range(1, max_retries + 1):
            retry_after = 0.0
            try:
                response = self._session.get(url, timeout=30)
                response.raise_for_status()
                return response.json()
            except requests.RequestException as exc:
                status = exc.response.status_code if exc.response is not None else None
                if status is not None and 400 <= status < 500 and status not in RETRYABLE_STATUS_CODES:
                    raise RuntimeError(f"Request failed for {url}: {exc}") from exc

                try:
                    retry_after = max(0.0, float(exc.response.headers.get("Retry-After", 0)))
                except (AttributeError, TypeError, ValueError):
                    retry_after = 0.0

                last_exc = exc
                logger.warning("Attempt %d/%d failed for %s: %s", attempt, max_retries, url, exc)

            if attempt < max_retries:
                delay = min(
                    settings.retry_delay_seconds * 2 ** (attempt - 1),
                    RETRY_MAX_DELAY_SECONDS,
                )
                time.sleep(max(delay, retry_after) + random.uniform(0, settings.retry_delay_seconds))

        raise RuntimeError(
            f"All {max_retries} attempts exhausted for {url}"
        ) from last_exc


# Module-level singleton — scrapers import this directly.
http_client = MLBHttpClient()
