from fractions import Fraction

import pytest

from aoc.data import example, inline_example
from solutions.y2026.day07 import (
    Coordinates,
    instructions_in,
    locations_fixed_by,
    part1,
    part2,
)

BARREL_BEHIND_A_HALFWAY_POINT = "NEAR is at 2,2\nMIDDLE is at 5,6\nMIDDLE is between X and NEAR\n"


def location_in(text: str, name: str) -> Coordinates:
    return locations_fixed_by(instructions_in(text))[name]


def every_kind_of_instruction() -> str:
    return "\n".join(inline_example(2026, 7, number) for number in (1, 2, 3))


def test_part1_follows_the_instructions_to_the_shovel() -> None:
    assert part1(example(2026, 7, 1)) == "10185,13797"


@pytest.mark.parametrize(
    ("name", "x", "y"),
    [
        pytest.param("B", 10623, 13546, id="an offset from a known location"),
        pytest.param("D", 10501, 13717, id="halfway between two known locations"),
        pytest.param("C", 10410, 13777, id="an offset from a halfway point"),
    ],
)
def test_part1_places_each_location_on_the_way_to_the_shovel(name: str, x: int, y: int) -> None:
    assert location_in(example(2026, 7, 1), name) == Coordinates(Fraction(x), Fraction(y))


@pytest.mark.parametrize(
    ("name", "x", "y"),
    [
        pytest.param("Y", 121, 464, id="an offset"),
        pytest.param("Z", 122, 460, id="exactly halfway"),
    ],
)
def test_part1_reads_each_kind_of_instruction(name: str, x: int, y: int) -> None:
    assert location_in(every_kind_of_instruction(), name) == Coordinates(Fraction(x), Fraction(y))


def test_part1_leaves_a_location_with_no_known_start_unplaced() -> None:
    assert "G" not in locations_fixed_by(instructions_in(example(2026, 7, 1)))


def test_part2_finds_the_barrel_from_the_halfway_point_it_is_one_end_of() -> None:
    assert part2(BARREL_BEHIND_A_HALFWAY_POINT) == "8,10"
