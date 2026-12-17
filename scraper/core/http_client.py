"""HTTP client for the MLB Stats API with retry logic."""

import logging
import time

import requests
from requests.exceptions import HTTPError

from .config import settings

logger = logging.getLogger(__name__)


class MLBHttpClient:
    """Thin wrapper around requests.Session with bounded retry logic."""

    def __init__(self) -> None:
        self._session = requests.Session()

    def get_json(self, url: str, max_retries: int = 10) -> dict:
        """Fetch JSON from *url*, retrying up to *max_retries* times on failure.

        Client errors (4xx except 429) fail fast without retrying.

        Raises:
            RuntimeError: if all retry attempts are exhausted, or the
                response is a non-retryable client error.
        """
        last_exc: Exception | None = None

        for attempt in range(1, max_retries + 1):
            try:
                response = self._session.get(url, timeout=30)
                response.raise_for_status()
                return response.json()
            except HTTPError as exc:
                status = exc.response.status_code if exc.response is not None else None
                if status is not None and status != 429 and 400 <= status < 500:
                    raise RuntimeError(f"Request failed for {url}: {exc}") from exc
                last_exc = exc
                logger.warning(
                    "Attempt %d/%d failed for %s: %s",
                    attempt,
                    max_retries,
                    url,
                    exc,
                )
                if attempt < max_retries:
                    time.sleep(settings.retry_delay_seconds)
            except Exception as exc:
                last_exc = exc
                logger.warning(
                    "Attempt %d/%d failed for %s: %s",
                    attempt,
                    max_retries,
                    url,
                    exc,
                )
                if attempt < max_retries:
                    time.sleep(settings.retry_delay_seconds)

        raise RuntimeError(
            f"All {max_retries} attempts exhausted for {url}"
        ) from last_exc


# Module-level singleton — scrapers import this directly.
http_client = MLBHttpClient()
