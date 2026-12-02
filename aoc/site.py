import os
from dataclasses import dataclass
from datetime import UTC, datetime
from pathlib import Path
from zoneinfo import ZoneInfo

import httpx
from bs4 import BeautifulSoup

ROOT = Path(__file__).resolve().parent.parent
CACHE = ROOT / ".cache"
NOTES = ROOT / "notes"
LOGS = ROOT / "logs"

BASE_URL = "https://adventofcode.com"
USER_AGENT = "github.com/gwhthompson/advent-of-code"
PUZZLE_TIMEZONE = ZoneInfo("America/New_York")


class SiteError(Exception):
    pass


class NotSignedInError(SiteError):
    def __init__(self) -> None:
        super().__init__(
            "Advent of Code did not accept the session cookie in AOC_SESSION. "
            "Stop and say so in the result note; do not retry."
        )


@dataclass(frozen=True)
class Puzzle:
    year: int
    day: int

    @property
    def unlock(self) -> datetime:
        return datetime(self.year, 12, self.day, tzinfo=PUZZLE_TIMEZONE)

    @property
    def url(self) -> str:
        return f"/{self.year}/day/{self.day}"

    @property
    def slug(self) -> str:
        return f"{self.year}-{self.day:02}"

    @property
    def cache_dir(self) -> Path:
        return CACHE / str(self.year) / f"{self.day:02}"

    @property
    def input_path(self) -> Path:
        return self.cache_dir / "input.txt"

    @property
    def puzzle_path(self) -> Path:
        return self.cache_dir / "puzzle.html"

    @property
    def examples_dir(self) -> Path:
        return self.cache_dir / "examples"

    @property
    def ledger_path(self) -> Path:
        return self.cache_dir / "attempts.json"

    @property
    def tests_path(self) -> Path:
        return ROOT / "tests" / f"y{self.year}" / f"test_day{self.day:02}.py"

    @property
    def note_path(self) -> Path:
        return NOTES / f"{self.slug}.md"


def now() -> datetime:
    return datetime.now(UTC)


def open_site() -> httpx.Client:
    cookie = os.environ.get("AOC_SESSION")
    if not cookie:
        raise SiteError("AOC_SESSION is not set, so the site cannot be reached.")
    return httpx.Client(
        base_url=BASE_URL,
        cookies={"session": cookie},
        headers={"User-Agent": USER_AGENT},
        timeout=30,
    )


def parse(html: str) -> BeautifulSoup:
    return BeautifulSoup(html, "html.parser")


def is_signed_in(page: BeautifulSoup) -> bool:
    return page.select_one("div.user") is not None
