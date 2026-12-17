"""Fetches game PKs from the MLB Stats API schedule endpoint."""

import logging
import re

from core.endpoints import schedule_url
from core.http_client import http_client

logger = logging.getLogger(__name__)

_DATE_RE = re.compile(r"^\d{4}[-_]\d{2}[-_]\d{2}$")


def normalize_date(value: str | None) -> str | None:
    """Normalize a ``YYYY_MM_DD`` or ``YYYY-MM-DD`` date to ``YYYY-MM-DD``.

    Returns *None* unchanged. Raises :class:`ValueError` for any other format.
    """
    if value is None:
        return None
    if not _DATE_RE.match(value):
        raise ValueError(f"Invalid date format {value!r}, expected YYYY_MM_DD or YYYY-MM-DD.")
    return value.replace("_", "-")


def get_schedule(
    date: str | None,
    start_date: str | None,
    end_date: str | None,
    sport_id: int,
    league_id: int,
) -> list[int]:
    """Return all game PKs matching the given date range and league.

    Args:
        date:       Single date (used when start_date/end_date are absent).
        start_date: Range start date.
        end_date:   Range end date.
        sport_id:   MLB Stats API sport identifier.
        league_id:  MLB Stats API league identifier.

    Returns:
        Sorted, deduplicated list of game PKs.
    """
    logger.info("Getting schedules.")

    date = normalize_date(date)
    start_date = normalize_date(start_date)
    end_date = normalize_date(end_date)

    league_param = "" if league_id == 1 else f"&leagueId={league_id}"

    if start_date and end_date:
        query = f"sportId={sport_id}{league_param}&startDate={start_date}&endDate={end_date}"
    elif date:
        query = f"sportId={sport_id}{league_param}&date={date}"
    else:
        query = f"sportId={sport_id}{league_param}"

    schedule = http_client.get_json(schedule_url(query))

    games: set[int] = {
        g["gamePk"]
        for d in schedule.get("dates", [])
        for g in d.get("games", [])
    }

    game_pks = sorted(games)
    logger.info("Done getting schedules. Found %d games.", len(game_pks))
    return game_pks
