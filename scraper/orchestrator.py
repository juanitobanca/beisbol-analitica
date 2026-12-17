"""Orchestrator: coordinates schedule fetching, scraping, and database insertion."""

import argparse
import json
import logging
from datetime import datetime as dt, timedelta as td
from pathlib import Path

from sqlalchemy import create_engine

import db
from constants import LEAGUE_ID, SPORT_ID
from constants.table_names import STG_OFFICIALS
from core.config import settings
from pipeline import ChunkResult, scrape_chunk
from scrapers import People, Transactions
from scheduler import get_schedule, normalize_date

logger = logging.getLogger(__name__)


def _scrape_and_insert_chunk(
    chunk: ChunkResult,
    engine,
    seen_ppl: set,
    seen_officials: set,
    seen_teams: set,
    people_scraper: People,
) -> None:
    """Insert all datasets from a single chunk into the database."""
    for scraper in (chunk.ctx, chunk.box, chunk.play):
        for table_name, dataset in scraper.datasets.items():
            db.insert_dataset(dataset, engine, table_name)

    box = chunk.box
    chunk_ppl = set(box.player_game_info["playerId"])
    chunk_officials = set(box.official_types["officialId"])

    new_ppl = chunk_ppl - seen_ppl
    new_officials = chunk_officials - seen_officials
    seen_ppl |= chunk_ppl
    seen_officials |= chunk_officials

    people_scraper.set_data(new_ppl)
    for table_name, dataset in people_scraper.datasets.items():
        db.insert_dataset(dataset, engine, table_name)

    people_scraper.set_data(new_officials)
    db.insert_dataset(people_scraper.people, engine, STG_OFFICIALS)

    ctx = chunk.ctx
    seen_teams.update(ctx.context_metrics["homeId"])
    seen_teams.update(ctx.context_metrics["awayId"])


def _write_failed_log(failed_game_pks: list[int], failed_file: str) -> None:
    """Persist failed game PKs so a later run can retry just them."""
    Path(failed_file).write_text(json.dumps({"game_pks": failed_game_pks}, indent=2), encoding="utf-8")
    logger.info("Wrote %d failed game PKs to %s.", len(failed_game_pks), failed_file)


def _load_retry_file(retry_file: str) -> list[int]:
    """Load game PKs previously saved by :func:`_write_failed_log`."""
    data = json.loads(Path(retry_file).read_text(encoding="utf-8"))
    game_pks = data.get("game_pks", [])
    if not isinstance(game_pks, list) or not all(isinstance(pk, int) for pk in game_pks):
        raise ValueError(f"Invalid retry file {retry_file!r}: expected {{\"game_pks\": [int, ...]}}.")
    return sorted(game_pks)


def run(
    game_pks: list[int],
    batch_size: int,
    engine,
    start_date: str,
    end_date: str,
    major_league: str,
    major_league_id: int,
    max_workers: int = 10,
    failed_file: str | None = None,
) -> None:
    """Scrape all games in batches and persist results to the database."""
    logger.info("Starting pipeline for %d games.", len(game_pks))

    seen_ppl: set = set()
    seen_officials: set = set()
    seen_teams: set = set()
    all_failed: list[int] = []
    people_scraper = People()
    transaction_scraper = Transactions()

    for chunk_start in range(0, len(game_pks), batch_size):
        chunk_games = game_pks[chunk_start: chunk_start + batch_size]
        chunk_num = (chunk_start + batch_size) // batch_size
        logger.info("Chunk %d: scraping %d games.", chunk_num, len(chunk_games))

        chunk = scrape_chunk(chunk_games, major_league, major_league_id, max_workers)
        all_failed.extend(chunk.failed_game_pks)

        _scrape_and_insert_chunk(
            chunk, engine,
            seen_ppl, seen_officials, seen_teams, people_scraper,
        )

    if seen_teams:
        valid_teams = {t for t in seen_teams if t}
        transaction_scraper.set_data(valid_teams, start_date=start_date, end_date=end_date)
        for table_name, dataset in transaction_scraper.datasets.items():
            db.insert_dataset(dataset, engine, table_name)

    if all_failed:
        logger.error(
            "Pipeline finished with %d/%d games failed: %s",
            len(all_failed), len(game_pks), all_failed,
        )
        if failed_file:
            _write_failed_log(sorted(all_failed), failed_file)
    else:
        logger.info("Pipeline finished successfully. %d games processed.", len(game_pks))


def _cli_date(value: str) -> str:
    """Argparse date type: accept YYYY_MM_DD or YYYY-MM-DD, store YYYY-MM-DD."""
    try:
        normalized = normalize_date(value)
    except ValueError as exc:
        raise argparse.ArgumentTypeError(str(exc)) from exc
    assert normalized is not None
    return normalized


if __name__ == "__main__":
    logging.basicConfig(
        level=logging.INFO,
        format="%(asctime)s [%(levelname)s] %(name)s: %(message)s",
    )

    default_date = (dt.today() - td(1)).strftime("%Y_%m_%d")

    parser = argparse.ArgumentParser(description="MLB Stats API Scrapper")
    parser.add_argument("--con", default=settings.default_db_connection)
    date_help = "Date format: YYYY_MM_DD or YYYY-MM-DD"
    parser.add_argument("--date", default=default_date, type=_cli_date, help=date_help)
    parser.add_argument("--startDate", dest="start_date", default=None, type=_cli_date, help=date_help)
    parser.add_argument("--endDate", dest="end_date", default=None, type=_cli_date, help=date_help)
    parser.add_argument("--batch", default=settings.default_batch_size, type=int)
    parser.add_argument("--lg", default=None, help="League code (e.g. MLB, LMB, SDC)")
    parser.add_argument("--workers", default=settings.default_workers, type=int)
    parser.add_argument("--failed-file", dest="failed_file", default="failed_game_pks.json",
                        help="Where to save failed game PKs for later retry (omit with --no-failed-file)")
    parser.add_argument("--no-failed-file", dest="failed_file", action="store_const", const=None,
                        help="Do not save a failed game PK log")
    parser.add_argument("--retry-file", dest="retry_file", default=None,
                        help="Retry game PKs from a failed-PK JSON file instead of the schedule")

    args = parser.parse_args()

    if args.lg not in LEAGUE_ID:
        parser.error(f"--lg must be one of {sorted(LEAGUE_ID)}.")
    if args.batch is not None and args.batch < 1:
        parser.error("--batch must be a positive integer.")
    if args.workers is not None and args.workers < 1:
        parser.error("--workers must be a positive integer.")

    major_league = args.lg
    major_league_id = LEAGUE_ID[args.lg]
    sport_id = SPORT_ID[args.lg]

    engine = create_engine(args.con)

    if args.retry_file:
        game_pks = _load_retry_file(args.retry_file)
        logger.info("Retrying %d games from %s.", len(game_pks), args.retry_file)
    else:
        game_pks = get_schedule(args.date, args.start_date, args.end_date, sport_id, major_league_id)

    # Transactions need a concrete range; fall back to the single date.
    effective_start = args.start_date or args.date
    effective_end = args.end_date or args.date
    run(
        game_pks, args.batch, engine,
        effective_start, effective_end,
        major_league, major_league_id,
        max_workers=args.workers,
        failed_file=args.failed_file,
    )
