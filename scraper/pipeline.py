"""Concurrent scraping pipeline: fetches and merges game data across threads."""

import logging
from concurrent.futures import ThreadPoolExecutor, as_completed
from dataclasses import dataclass
from typing import Callable, Literal

from scrapers import Boxscore, ContextMetrics, PlayByPlay
from scrapers.base import BaseScraper

logger = logging.getLogger(__name__)

ScraperKind = Literal["box", "play", "ctx"]
Fetcher = Callable[[int, str, int], BaseScraper]


def _fetch_box(game_pk: int, major_league: str, major_league_id: int) -> BaseScraper:
    scraper = Boxscore()
    scraper.set_data([game_pk])
    return scraper


def _fetch_play(game_pk: int, major_league: str, major_league_id: int) -> BaseScraper:
    scraper = PlayByPlay()
    scraper.set_data([game_pk])
    return scraper


def _fetch_ctx(game_pk: int, major_league: str, major_league_id: int) -> BaseScraper:
    scraper = ContextMetrics()
    scraper.set_data([game_pk], major_league, major_league_id)
    return scraper


_FETCHERS: dict[ScraperKind, Fetcher] = {
    "box": _fetch_box,
    "play": _fetch_play,
    "ctx": _fetch_ctx,
}


@dataclass
class ChunkResult:
    """Holds all scraped datasets for a batch of games."""

    box: Boxscore
    play: PlayByPlay
    ctx: ContextMetrics
    failed_game_pks: list[int]


def _merge_scraper(accumulator: BaseScraper, fetched: BaseScraper) -> None:
    """Merge all registered datasets from *fetched* into *accumulator*."""
    for table_name, dataset in accumulator.datasets.items():
        for key in dataset:
            dataset[key].extend(fetched.datasets[table_name][key])


def _fetch_one(
    game_pk: int,
    kind: ScraperKind,
    major_league: str,
    major_league_id: int,
) -> tuple[ScraperKind, BaseScraper]:
    """Scrape one endpoint for a single game. Designed to run in a thread."""
    return kind, _FETCHERS[kind](game_pk, major_league, major_league_id)


def scrape_chunk(
    game_pks: list[int],
    major_league: str,
    major_league_id: int,
    max_workers: int,
) -> ChunkResult:
    """Concurrently scrape a list of games and return merged results.

    Each (game, endpoint) pair is a task on a single pool, so the three
    endpoint calls for a game run in parallel while total concurrency never
    exceeds *max_workers*. A game is merged only when all three endpoints
    succeed; otherwise it is reported in ``failed_game_pks``.

    Args:
        game_pks:        Game PKs to scrape in this chunk.
        major_league:    League code string (e.g. "MLB").
        major_league_id: Numeric league identifier.
        max_workers:     Thread pool size.

    Returns:
        A :class:`ChunkResult` with all datasets merged and ready for insertion.
    """
    box_acc = Boxscore()
    play_acc = PlayByPlay()
    ctx_acc = ContextMetrics()
    failed: set[int] = set()
    fetched: dict[int, dict[ScraperKind, BaseScraper]] = {}

    with ThreadPoolExecutor(max_workers=max_workers) as pool:
        futures = {
            pool.submit(_fetch_one, gk, kind, major_league, major_league_id): (gk, kind)
            for gk in game_pks
            for kind in _FETCHERS
        }
        for future in as_completed(futures):
            gk, kind = futures[future]
            try:
                _, scraper = future.result()
            except Exception as exc:
                logger.error("Game %s (%s) failed: %s", gk, kind, exc)
                failed.add(gk)
                continue
            if gk in failed:
                continue
            fetched.setdefault(gk, {})[kind] = scraper

    for gk, parts in fetched.items():
        if gk in failed or set(parts) != set(_FETCHERS):
            if gk not in failed:
                logger.error("Game %s failed: incomplete endpoint results.", gk)
            failed.add(gk)
            continue
        _merge_scraper(box_acc, parts["box"])
        _merge_scraper(play_acc, parts["play"])
        _merge_scraper(ctx_acc, parts["ctx"])

    failed_pks = sorted(failed)
    if failed_pks:
        logger.warning(
            "Chunk finished with %d/%d games failed: %s",
            len(failed_pks), len(game_pks), failed_pks,
        )

    return ChunkResult(box=box_acc, play=play_acc, ctx=ctx_acc, failed_game_pks=failed_pks)
