"""Orchestrator: coordinates schedule fetching, scraping, and database insertion."""

import argparse
import json
import logging
from datetime import datetime as dt
from datetime import timedelta as td

from sqlalchemy import create_engine

import db
from constants import LEAGUE_ID, SPORT_ID
from constants.table_names import STG_OFFICIALS
from core.config import settings
from pipeline import ChunkResult, scrape_chunk
from scheduler import get_schedule, normalize_date
from scrapers import People, Transactions

logger = logging.getLogger(__name__)

DEFAULT_FAILED_FILE = "failed_game_pks.json"


def _positive_int(value: str) -> int:
    """Parse a CLI integer that must be strictly positive."""
    try:
        number = int(value)
    except ValueError:
        raise argparse.ArgumentTypeError(f"debe ser un entero, no {value!r}.") from None
    if number <= 0:
        raise argparse.ArgumentTypeError(f"debe ser un entero positivo, no {value!r}.")
    return number


def _load_retry_file(path: str) -> list[int]:
    """Load game PKs from a checkpoint JSON written by a previous run.

    Accepts the {"failed_game_pks": [...]} format this module writes,
    or a bare JSON list of ints. Returns them sorted and deduplicated.

    Raises:
        ValueError: if the file cannot be read or has no integer PKs.
    """
    try:
        with open(path) as f:
            payload = json.load(f)
    except (OSError, ValueError) as exc:
        raise ValueError(f"No se pudo leer el archivo de reintento {path!r}: {exc}") from exc

    if isinstance(payload, dict):
        if "failed_game_pks" not in payload:
            raise ValueError(f"El archivo {path!r} no contiene la clave 'failed_game_pks'.")
        payload = payload["failed_game_pks"]

    if not isinstance(payload, list) or not all(isinstance(pk, int) for pk in payload):
        raise ValueError(f"El archivo {path!r} debe contener una lista de game PKs enteros.")

    return sorted(set(payload))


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


def run(
    game_pks: list[int],
    batch_size: int,
    engine,
    start_date: str | None,
    end_date: str | None,
    major_league: str,
    major_league_id: int,
    max_workers: int = 10,
    failed_path: str | None = None,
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
        failed = sorted(set(all_failed))
        logger.error(
            "Pipeline finished with %d/%d games failed: %s",
            len(failed), len(game_pks), failed,
        )
        if failed_path:
            with open(failed_path, "w") as f:
                json.dump({"failed_game_pks": failed}, f)
            logger.info("Failed game PKs written to %s.", failed_path)
    else:
        logger.info("Pipeline finished successfully. %d games processed.", len(game_pks))


def main(argv: list[str] | None = None) -> None:
    """Parse CLI args and run the pipeline, optionally from a retry file."""
    logging.basicConfig(
        level=logging.INFO,
        format="%(asctime)s [%(levelname)s] %(name)s: %(message)s",
    )

    default_date = (dt.today() - td(1)).strftime("%Y_%m_%d")

    parser = argparse.ArgumentParser(description="MLB Stats API Scrapper")
    parser.add_argument("--con", default=settings.default_db_connection)
    parser.add_argument("--date", default=default_date, help="Date format: YYYY_MM_DD")
    parser.add_argument("--startDate", dest="start_date", default=None, help="Date format: YYYY_MM_DD")
    parser.add_argument("--endDate", dest="end_date", default=None, help="Date format: YYYY_MM_DD")
    parser.add_argument("--batch", default=settings.default_batch_size, type=_positive_int)
    parser.add_argument("--lg", required=True, choices=sorted(LEAGUE_ID),
                        help="League code (e.g. MLB, LMB, SDC)")
    parser.add_argument("--workers", default=settings.default_workers, type=_positive_int)
    parser.add_argument("--retry-file", dest="retry_file", default=None,
                        help="JSON with failed game PKs; skips the schedule query")
    parser.add_argument("--failed-file", dest="failed_file", default=DEFAULT_FAILED_FILE,
                        help="Where to write the JSON of failed game PKs")

    args = parser.parse_args(argv)

    major_league = args.lg
    major_league_id = LEAGUE_ID[args.lg]
    sport_id = SPORT_ID[args.lg]

    engine = create_engine(args.con)

    try:
        date = normalize_date(args.date)
        start_date = normalize_date(args.start_date)
        end_date = normalize_date(args.end_date)
    except ValueError as exc:
        parser.error(str(exc))

    if args.retry_file:
        try:
            game_pks = _load_retry_file(args.retry_file)
        except ValueError as exc:
            parser.error(str(exc))
    else:
        game_pks = get_schedule(date, start_date, end_date, sport_id, major_league_id)

    if start_date is None and end_date is None:
        tx_start = tx_end = date
    else:
        tx_start, tx_end = start_date, end_date

    run(
        game_pks, args.batch, engine,
        tx_start, tx_end,
        major_league, major_league_id,
        max_workers=args.workers,
        failed_path=args.failed_file,
    )


if __name__ == "__main__":
    main()
