import json
import os
from collections.abc import Callable
from dataclasses import dataclass
from datetime import datetime, timedelta
from typing import TypedDict

import httpx

from aoc.site import CACHE, Puzzle, SiteError, now

SECONDS_BETWEEN_READS = 900
LONGEST_NAME_SHOWN = 40

Clock = Callable[[], datetime]


class Star(TypedDict):
    get_star_ts: int


class BoardMember(TypedDict):
    id: int
    name: str | None
    local_score: int
    completion_day_level: dict[str, dict[str, Star]]


class Board(TypedDict):
    members: dict[str, BoardMember]


@dataclass(frozen=True)
class MemberDay:
    name: str
    local_score: int
    star_delays: dict[int, timedelta]


def read_board(puzzle: Puzzle, http: httpx.Client, clock: Clock = now) -> list[MemberDay]:
    board_id = os.environ.get("AOC_BOARD_ID")
    if not board_id:
        raise SiteError("AOC_BOARD_ID is not set, so no board can be read. Say so in the note.")
    saved = CACHE / f"board-{puzzle.year}.json"
    if saved.exists():
        age = clock().timestamp() - saved.stat().st_mtime
        if age < SECONDS_BETWEEN_READS:
            raise SiteError(
                f"The board was read {int(age)} seconds ago and the site allows one read "
                f"every {SECONDS_BETWEEN_READS} seconds. Do not wait for it: say so in the note."
            )
    response = http.get(f"/{puzzle.year}/leaderboard/private/view/{board_id}.json")
    if response.status_code != httpx.codes.OK:
        raise SiteError(
            f"The board answered {response.status_code}. Do not retry: say so in the note."
        )
    CACHE.mkdir(parents=True, exist_ok=True)
    saved.write_text(response.text)
    return members_on_day(json.loads(response.text), puzzle)


def printable(name: str) -> str:
    return "".join(character for character in name if character.isprintable())[:LONGEST_NAME_SHOWN]


def members_on_day(board: Board, puzzle: Puzzle) -> list[MemberDay]:
    return [
        MemberDay(
            name=printable(member["name"] or f"anonymous user {member['id']}"),
            local_score=member["local_score"],
            star_delays={
                int(part): datetime.fromtimestamp(star["get_star_ts"], puzzle.unlock.tzinfo)
                - puzzle.unlock
                for part, star in member["completion_day_level"].get(str(puzzle.day), {}).items()
            },
        )
        for member in board["members"].values()
    ]
