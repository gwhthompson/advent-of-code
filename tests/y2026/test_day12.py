from collections import deque

import pytest

from aoc.data import example, puzzle_input
from solutions.y2026.day12 import (
    EMPTY,
    EXPANSIONS,
    SIDES,
    WORKSHOP_ROOM,
    Cell,
    Room,
    fewest_steps,
    parse,
    part1,
)

CORNER_HEIGHT = 26
CORNER_WIDTH = 70


def name_at(rooms: dict[str, Room], expansions: int, row: int, column: int) -> str:
    width = len(rooms[WORKSHOP_ROOM].template)
    name = WORKSHOP_ROOM
    for level in range(expansions, -1, -1):
        scale = width**level
        name = rooms[name].template[row // scale % width][column // scale % width]
    return name


def names_map(rooms: dict[str, Room], expansions: int) -> list[str]:
    across = range(len(rooms[WORKSHOP_ROOM].template) ** (expansions + 1))
    return ["".join(name_at(rooms, expansions, row, column) for column in across) for row in across]


def deployed_map(rooms: dict[str, Room], expansions: int, height: int, width: int) -> list[str]:
    room_width = len(rooms[WORKSHOP_ROOM].shape)
    return [
        "".join(
            rooms[name_at(rooms, expansions, row // room_width, column // room_width)].shape[
                row % room_width
            ][column % room_width]
            for column in range(width)
        )
        for row in range(height)
    ]


def steps_walking_the_whole_map(text: str, expansions: int) -> int:
    rooms = parse(text)
    across = len(rooms[WORKSHOP_ROOM].shape) ** (expansions + 2)
    whole_map = deployed_map(rooms, expansions, across, across)
    starts = [Cell(row, 0) for row in range(across) if whole_map[row][0] == EMPTY]
    steps = dict.fromkeys(starts, 0)
    frontier = deque(starts)
    while frontier:
        cell = frontier.popleft()
        if cell.column == across - 1:
            return steps[cell]
        for side in SIDES:
            beside = Cell(cell.row + side.down, cell.column + side.right)
            if (
                0 <= beside.row < across
                and 0 <= beside.column < across
                and whole_map[beside.row][beside.column] == EMPTY
                and beside not in steps
            ):
                steps[beside] = steps[cell] + 1
                frontier.append(beside)
    raise ValueError(expansions)


def test_part1_crosses_the_example_workshop_before_any_expansion() -> None:
    assert fewest_steps(example(2026, 12, 1), 0) == 40


def test_part1_crosses_the_fully_expanded_example_workshop() -> None:
    assert part1(example(2026, 12, 1)) == 19472200


def test_part1_starts_from_the_first_diagram_of_the_workshop_room() -> None:
    assert names_map(parse(example(2026, 12, 1)), 0) == example(2026, 12, 4).splitlines()


def test_part1_one_expansion_gives_the_map_of_names_in_the_text() -> None:
    assert names_map(parse(example(2026, 12, 1)), 1) == example(2026, 12, 5).splitlines()


def test_part1_deploying_the_first_map_gives_the_walls_in_the_text() -> None:
    drawn = example(2026, 12, 2).splitlines()
    assert deployed_map(parse(example(2026, 12, 1)), 0, len(drawn), len(drawn)) == drawn


@pytest.mark.parametrize(
    ("expansions", "block"),
    [
        pytest.param(1, 6, id="after one expansion"),
        pytest.param(EXPANSIONS, 7, id="after all eight expansions"),
    ],
)
def test_part1_the_top_left_corner_matches_the_one_drawn(expansions: int, block: int) -> None:
    drawn = [line[:CORNER_WIDTH] for line in example(2026, 12, block).splitlines()[:CORNER_HEIGHT]]
    rooms = parse(example(2026, 12, 1))
    assert deployed_map(rooms, expansions, CORNER_HEIGHT, CORNER_WIDTH) == drawn


@pytest.mark.parametrize(
    "expansions",
    [
        pytest.param(0, id="before any expansion"),
        pytest.param(1, id="after one expansion"),
    ],
)
def test_part1_agrees_with_walking_the_whole_example_map(expansions: int) -> None:
    text = example(2026, 12, 1)
    assert fewest_steps(text, expansions) == steps_walking_the_whole_map(text, expansions)


def test_part1_agrees_with_walking_the_whole_unexpanded_map_of_the_real_input() -> None:
    text = puzzle_input(2026, 12)
    assert fewest_steps(text, 0) == steps_walking_the_whole_map(text, 0)
