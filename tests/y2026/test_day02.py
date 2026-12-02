import pytest

from aoc.data import inline_example
from solutions.y2026.day02 import distance_to_next, part1, part2


@pytest.mark.parametrize(
    ("current_colour", "instructed_colour", "distance"),
    [
        pytest.param("r", "o", 1, id="orange is directly in front of red"),
        pytest.param("r", "r", 6, id="red is a full pattern away from red"),
        pytest.param("o", "r", 5, id="red is five waypoints on from orange"),
    ],
)
def test_part1_measures_the_distance_to_the_next_waypoint_of_a_colour(
    current_colour: str, instructed_colour: str, distance: int
) -> None:
    assert distance_to_next(current_colour, instructed_colour) == distance


@pytest.mark.parametrize(
    ("program", "distance"),
    [
        pytest.param(inline_example(2026, 2, 1), 16, id="the walked-through program"),
        pytest.param(inline_example(2026, 2, 2), 11, id="the colours in order"),
        pytest.param(inline_example(2026, 2, 3), 30, id="the colours in reverse"),
        pytest.param(inline_example(2026, 2, 4), 35, id="violet six times"),
    ],
)
def test_part1_totals_the_distance_a_program_travels(program: str, distance: int) -> None:
    assert part1(program) == distance


@pytest.mark.parametrize(
    ("program", "distance"),
    [
        pytest.param(inline_example(2026, 2, 5), 32, id="the walked-through program"),
        pytest.param(inline_example(2026, 2, 6), 33, id="a program with three violets"),
        pytest.param(inline_example(2026, 2, 7), 55, id="a ten-instruction program"),
        pytest.param(inline_example(2026, 2, 8), 103, id="the colours in order three times"),
    ],
)
def test_part2_totals_the_distance_the_rearranged_program_travels(
    program: str, distance: int
) -> None:
    assert part2(program) == distance
