from pathlib import Path

import httpx
import pytest

from aoc import board
from aoc.board import Board, members_on_day, read_board
from aoc.site import Puzzle, SiteError
from tests.runner.conftest import site_answering


def test_member_names_reach_the_session_short_and_free_of_control_characters() -> None:
    unlock = int(Puzzle(2025, 3).unlock.timestamp())
    board: Board = {
        "members": {
            "1": {
                "id": 1,
                "name": "Ada\n\x1b[31m" + "x" * 80,
                "local_score": 4,
                "completion_day_level": {"3": {"1": {"get_star_ts": unlock + 90}}},
            },
            "2": {"id": 2, "name": None, "local_score": 0, "completion_day_level": {}},
        }
    }

    ada, anonymous = members_on_day(board, Puzzle(2025, 3))

    assert ada.name == "Ada[31m" + "x" * 33
    assert ada.star_delays[1].total_seconds() == 90
    assert anonymous.name == "anonymous user 2"
    assert anonymous.star_delays == {}


def test_the_board_read_is_the_one_named_in_the_environment(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    paths_read: list[str] = []

    def board_page(request: httpx.Request) -> httpx.Response:
        paths_read.append(request.url.path)
        return httpx.Response(200, json={"members": {}})

    monkeypatch.setenv("AOC_BOARD_ID", "1234")
    monkeypatch.setattr(board, "CACHE", tmp_path)

    read_board(Puzzle(2025, 3), site_answering(board_page))

    assert paths_read == ["/2025/leaderboard/private/view/1234.json"]


def test_no_board_is_read_when_the_environment_names_none(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    monkeypatch.delenv("AOC_BOARD_ID", raising=False)

    with pytest.raises(SiteError, match="AOC_BOARD_ID is not set"):
        read_board(Puzzle(2025, 3), httpx.Client())
