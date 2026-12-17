"""Dataset utilities shared across all scrapers."""

import logging
from typing import Any

logger = logging.getLogger(__name__)

Dataset = dict[str, list[Any]]


class DatasetAlignmentError(ValueError):
    """Raised when dataset columns have mismatched lengths."""


def create_dataset(fields: list[str], meta_fields: list[str] | None) -> Dataset:
    """Build an empty dataset dict with one empty list per field name.

    Args:
        fields:      Domain fields (stats, attributes, etc.).
        meta_fields: Optional metadata fields prepended to every row
                     (e.g. ``["gamePk", "teamId"]``).
    """
    dataset: Dataset = {}
    if meta_fields:
        for field in meta_fields:
            dataset[field] = []
    for field in fields:
        dataset[field] = []
    return dataset


def json_is_valid(json_data: dict) -> bool:
    """Return *True* when the API response contains usable game data.

    The MLB Stats API returns a JSON object with a ``"message"`` key when
    something goes wrong server-side (sort-order violations, unknown games,
    etc.).  Responses carrying the ``"Comparison method violates its general
    contract!"`` message or ``messageNumber`` 1 or 13 have been observed as
    server-side error markers and must be skipped rather than parsed.
    """
    if not json_data.keys():
        logger.debug("json_is_valid: empty response object, skipping.")
        return False

    if "message" in json_data and (
        json_data["message"] == "Comparison method violates its general contract!"
        or json_data.get("messageNumber") in [1, 13]
    ):
        logger.debug(
            "json_is_valid: server-side error marker (message=%r, messageNumber=%r), skipping.",
            json_data.get("message"),
            json_data.get("messageNumber"),
        )
        return False

    return True
