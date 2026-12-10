from typing import NamedTuple

import pytest

from aoc.data import example, inline_example
from solutions.y2026.day10 import (
    DOWN,
    LEFT,
    RIGHT,
    ROBOT,
    UP,
    Area,
    Direction,
    Positions,
    Region,
    Tile,
    after_broadcast,
    areas_of,
    fewest_broadcast_instructions,
    fewest_instructions,
    instructions_per_robot,
    part1,
    part2,
    regions_in,
)

DIRECTION_LETTERS = {"U": UP, "D": DOWN, "L": LEFT, "R": RIGHT}
DIRECTION_WORDS = {"up": UP, "down": DOWN, "left": LEFT, "right": RIGHT}
BROADCAST_PRODUCT = 21 * 16 * 34


class Step(NamedTuple):
    direction: Direction
    robots: set[Tile]


def example_region(number: int) -> Region:
    return regions_in(example(2026, 10, 1))[number - 1]


def walkthrough_steps() -> list[Step]:
    steps = []
    for frame in example(2026, 10, 3).strip("\n").split("\n\n")[1:]:
        heading, *rows = frame.splitlines()
        word = heading.split("(")[1].rstrip("):")
        steps.append(Step(DIRECTION_WORDS[word], set(Region(tuple(rows)).tiles_showing(ROBOT))))
    return steps


def robot_tiles(areas: list[Area], positions: Positions) -> set[Tile]:
    return {area.tiles[tile] for area, tile in zip(areas, positions, strict=True)}


def test_part1_multiplies_the_fewest_instructions_of_every_region() -> None:
    assert part1(example(2026, 10, 1)) == 48384


def test_part1_first_region_shown_alone_needs_28_instructions() -> None:
    assert part1(example(2026, 10, 2)) == 28


@pytest.mark.parametrize(
    ("region", "expected"),
    [
        pytest.param(1, 28, id="first region"),
        pytest.param(2, 36, id="second region"),
        pytest.param(3, 48, id="third region"),
    ],
)
def test_part1_finds_the_fewest_instructions_of_each_region(region: int, expected: int) -> None:
    assert fewest_instructions(example_region(region)) == expected


def test_part1_walks_each_robot_of_the_first_region_as_far_as_the_text_does() -> None:
    assert instructions_per_robot(example_region(1)) == [8, 8, 12]


def test_part2_multiplies_the_fewest_broadcast_instructions_of_every_region() -> None:
    assert part2(example(2026, 10, 1)) == BROADCAST_PRODUCT


@pytest.mark.parametrize(
    ("region", "expected"),
    [
        pytest.param(1, 21, id="first region"),
        pytest.param(2, 16, id="second region"),
        pytest.param(3, 34, id="third region"),
    ],
)
def test_part2_finds_the_fewest_broadcast_instructions_of_each_region(
    region: int, expected: int
) -> None:
    assert fewest_broadcast_instructions(example_region(region)) == expected


def test_part2_moves_the_robots_as_the_walkthrough_shows_after_every_instruction() -> None:
    areas = areas_of(example_region(1))
    positions = tuple(area.robot for area in areas)
    robots_seen = []
    for step in walkthrough_steps():
        positions = after_broadcast(areas, positions, step.direction)
        robots_seen.append(robot_tiles(areas, positions))
    assert robots_seen == [step.robots for step in walkthrough_steps()]


@pytest.mark.parametrize(
    ("region", "sequence"),
    [
        pytest.param(1, 1, id="first region"),
        pytest.param(2, 2, id="second region"),
        pytest.param(3, 3, id="third region"),
    ],
)
def test_part2_sequence_from_the_text_shelters_every_robot(region: int, sequence: int) -> None:
    areas = areas_of(example_region(region))
    positions = tuple(area.robot for area in areas)
    for letter in inline_example(2026, 10, sequence):
        positions = after_broadcast(areas, positions, DIRECTION_LETTERS[letter])
    assert positions == tuple(area.shelter for area in areas)
