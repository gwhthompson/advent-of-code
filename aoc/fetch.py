import time
from collections.abc import Callable
from dataclasses import dataclass
from datetime import datetime, timedelta

import httpx
from bs4 import Tag

from aoc.site import NotSignedInError, Puzzle, SiteError, is_signed_in, now, parse

FIRST_REQUEST_AFTER_UNLOCK = timedelta(seconds=2)
LONGEST_WAIT_FOR_UNLOCK = timedelta(minutes=1)
SECONDS_BETWEEN_RETRIES = 5
RETRY_FOR = timedelta(minutes=5)

Sleep = Callable[[float], None]
Clock = Callable[[], datetime]


@dataclass(frozen=True)
class Fetched:
    parts_visible: int
    accepted_answers: list[str]
    example_count: int
    input_line_count: int


def fetch(
    puzzle: Puzzle, http: httpx.Client, clock: Clock = now, sleep: Sleep = time.sleep
) -> Fetched:
    wait_for_unlock(puzzle, clock, sleep)
    page = get_once_unlocked(http, puzzle.url, clock, sleep)
    page.raise_for_status()
    parts, accepted_answers = save_puzzle(puzzle, page.text)
    example_count = save_examples(puzzle, parts)
    if not puzzle.input_path.exists():
        save_input(puzzle, http, clock, sleep)
    return Fetched(
        parts_visible=len(parts),
        accepted_answers=accepted_answers,
        example_count=example_count,
        input_line_count=len(puzzle.input_path.read_text().splitlines()),
    )


def wait_for_unlock(puzzle: Puzzle, clock: Clock, sleep: Sleep) -> None:
    wait = puzzle.unlock + FIRST_REQUEST_AFTER_UNLOCK - clock()
    if wait > LONGEST_WAIT_FOR_UNLOCK:
        raise SiteError(f"{puzzle.slug} does not unlock until {puzzle.unlock.isoformat()}.")
    if wait > timedelta(0):
        sleep(wait.total_seconds())


def get_once_unlocked(http: httpx.Client, url: str, clock: Clock, sleep: Sleep) -> httpx.Response:
    last_failure = ""
    give_up_at = clock() + RETRY_FOR
    while clock() < give_up_at:
        try:
            response = http.get(url)
        except httpx.TransportError as unreachable:
            last_failure = type(unreachable).__name__
        else:
            if response.status_code != httpx.codes.NOT_FOUND and not response.is_server_error:
                return response
            last_failure = str(response.status_code)
        sleep(SECONDS_BETWEEN_RETRIES)
    raise SiteError(
        f"{url} still answered {last_failure} after five minutes of retries. A 404 means the "
        "puzzle is not unlocked; a 500 on every request can mean a malformed session cookie."
    )


def save_puzzle(puzzle: Puzzle, html: str) -> tuple[list[Tag], list[str]]:
    page = parse(html)
    if not is_signed_in(page):
        raise NotSignedInError()
    kept = [
        tag
        for tag in page.select("main > article.day-desc, main > p")
        if tag.name == "article" or "Your puzzle answer was" in tag.get_text()
    ]
    parts = [tag for tag in kept if tag.name == "article"]
    title = parts[0].find("h2") if parts else None
    if title is None or f"Day {puzzle.day}:" not in title.get_text():
        raise SiteError(f"The site did not return the puzzle page for day {puzzle.day}.")
    accepted_answers = [
        code.get_text()
        for tag in kept
        if tag.name == "p" and (code := tag.find("code")) is not None
    ]
    puzzle.cache_dir.mkdir(parents=True, exist_ok=True)
    puzzle.puzzle_path.write_text("\n".join(str(tag) for tag in kept) + "\n")
    return parts, accepted_answers


def save_examples(puzzle: Puzzle, parts: list[Tag]) -> int:
    blocks = [block for part in parts for block in part.find_all("pre")]
    puzzle.examples_dir.mkdir(parents=True, exist_ok=True)
    for number, block in enumerate(blocks, start=1):
        (puzzle.examples_dir / f"{number:02}.txt").write_text(block.get_text())
    return len(blocks)


def save_input(puzzle: Puzzle, http: httpx.Client, clock: Clock, sleep: Sleep) -> None:
    response = get_once_unlocked(http, f"{puzzle.url}/input", clock, sleep)
    if response.status_code == httpx.codes.BAD_REQUEST:
        raise NotSignedInError()
    response.raise_for_status()
    puzzle.input_path.write_text(response.text)
