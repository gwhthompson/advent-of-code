import re

from aoc.data import example, inline_example
from solutions.y2026.day06 import (
    Layout,
    Position,
    laid_out,
    part1,
    position_once_oriented,
    wires_in,
)

LIGHT_ID = re.compile(r"\d+")
EXAMPLE_SOUGHT_LIGHT = 7


def known_position(inline_number: int) -> Position:
    x, y = inline_example(2026, 6, inline_number).split(",")
    return Position(int(x), int(y))


def rows_and_columns_pictured() -> set[frozenset[int]]:
    rows = [
        [int(light) for light in LIGHT_ID.findall(line)]
        for line in example(2026, 6, 2).splitlines()
        if LIGHT_ID.search(line)
    ]
    return {frozenset(row) for row in rows} | {
        frozenset(column) for column in zip(*rows, strict=True)
    }


def rows_and_columns_of(layout: Layout) -> set[frozenset[int]]:
    columns = {
        frozenset(light for light, position in layout.items() if position.x == x)
        for x in {position.x for position in layout.values()}
    }
    rows = {
        frozenset(light for light, position in layout.items() if position.y == y)
        for y in {position.y for position in layout.values()}
    }
    return rows | columns


def test_part1_finds_the_light_in_the_middle_of_the_grid() -> None:
    assert part1(example(2026, 6, 1)) == 6


def test_part2_unfolds_the_manual_into_the_pictured_rows_and_columns() -> None:
    layout = laid_out(wires_in(example(2026, 6, 1)))
    assert rows_and_columns_of(layout) == rows_and_columns_pictured()


def test_part2_places_a_light_once_the_grid_is_oriented() -> None:
    known_positions = {1: known_position(1), 2: known_position(2), 3: known_position(3)}
    sought = position_once_oriented(example(2026, 6, 1), known_positions, EXAMPLE_SOUGHT_LIGHT)
    assert sought == Position(12, 22)
