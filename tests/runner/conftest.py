import os
from collections.abc import Callable
from datetime import UTC, datetime, timedelta
from pathlib import Path

import httpx
import pytest

from aoc import site
from aoc.site import Puzzle

Handler = Callable[[httpx.Request], httpx.Response]


@pytest.fixture(autouse=True)
def no_repository_named_by_a_commit_hook(monkeypatch: pytest.MonkeyPatch) -> None:
    for name in [name for name in os.environ if name.startswith("GIT_")]:
        monkeypatch.delenv(name)


@pytest.fixture
def puzzle(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> Puzzle:
    monkeypatch.setattr(site, "CACHE", tmp_path / ".cache")
    return Puzzle(2025, 3)


class FakeTime:
    def __init__(self, start: datetime) -> None:
        self.current = start
        self.sleeps: list[float] = []

    def clock(self) -> datetime:
        return self.current

    def sleep(self, seconds: float) -> None:
        self.sleeps.append(seconds)
        self.current += timedelta(seconds=seconds)


@pytest.fixture
def long_after_unlock() -> FakeTime:
    return FakeTime(datetime(2026, 1, 1, tzinfo=UTC))


def site_answering(handler: Handler) -> httpx.Client:
    return httpx.Client(base_url=site.BASE_URL, transport=httpx.MockTransport(handler))
