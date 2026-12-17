"""Fetches game PKs from the MLB Stats API schedule endpoint."""

import logging
from datetime import datetime as dt

from core.endpoints import schedule_url
from core.http_client import http_client

logger = logging.getLogger(__name__)


def normalize_date(value: str | None) -> str | None:
    """Normalize a date to YYYY-MM-DD.

    Accepts YYYY_MM_DD and YYYY-MM-DD. Returns None unchanged.

    Raises:
        ValueError: if the value matches neither accepted format.
    """
    if value is None:
        return None
    try:
        return dt.strptime(value.replace("_", "-"), "%Y-%m-%d").strftime("%Y-%m-%d")
    except ValueError:
        raise ValueError(f"Formato de fecha inválido: {value!r}. Usa YYYY_MM_DD o YYYY-MM-DD.") from None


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
        Deduplicated, sorted list of game PKs.
    """
    logger.info("Getting schedules.")

    date = normalize_date(date)
    start_date = normalize_date(start_date)
    end_date = normalize_date(end_date)

    games: set[int] = set()

    league_param = "" if league_id == 1 else f"&leagueId={league_id}"

    if start_date and end_date:
        query = f"sportId={sport_id}{league_param}&startDate={start_date}&endDate={end_date}"
    elif date:
        query = f"sportId={sport_id}{league_param}&date={date}"
    else:
        query = f"sportId={sport_id}{league_param}"

    schedule = http_client.get_json(schedule_url(query))

    for d in schedule.get("dates", []):
        for g in d.get("games", []):
            if "gamePk" in g:
                games.add(g["gamePk"])

    logger.info("Done getting schedules. Found %d games.", len(games))
    return sorted(games)
