import pytest

from aoc.data import example
from solutions.y2026.day09 import (
    DAMAGED,
    Board,
    Tile,
    board_in,
    fully_repaired,
    part1,
    part2,
    partly_repaired,
    print_time,
)


def example_board(block: int) -> Board:
    return board_in(example(2026, 9, block))


def tiles_repaired_differently(walkthrough: Board, repaired: Board) -> list[Tile]:
    return [
        tile
        for tile in walkthrough.traces()
        if walkthrough.shape_at(tile) not in (DAMAGED, repaired.shape_at(tile))
    ]


@pytest.mark.parametrize(
    ("block", "expected"),
    [
        pytest.param(1, 290521, id="small board"),
        pytest.param(6, 50104, id="tiny board with nothing damaged"),
        pytest.param(7, 1853455, id="larger board"),
    ],
)
def test_part1_adds_up_the_print_time_of_every_known_trace(block: int, expected: int) -> None:
    assert part1(example(2026, 9, block)) == expected


@pytest.mark.parametrize(
    ("damaged_block", "repaired_block"),
    [
        pytest.param(1, 5, id="small board"),
        pytest.param(7, 8, id="larger board"),
    ],
)
def test_part1_deduces_the_traces_the_text_shows(damaged_block: int, repaired_block: int) -> None:
    assert partly_repaired(example_board(damaged_block)) == example_board(repaired_block)


@pytest.mark.parametrize(
    "walkthrough_block",
    [
        pytest.param(2, id="top left corner"),
        pytest.param(3, id="left of the top obstruction"),
        pytest.param(4, id="between the two"),
    ],
)
def test_part1_deduces_each_trace_the_walkthrough_deduces(walkthrough_block: int) -> None:
    repaired = partly_repaired(example_board(1))
    assert tiles_repaired_differently(example_board(walkthrough_block), repaired) == []


def test_part1_print_time_of_the_repaired_small_board_is_the_one_given() -> None:
    assert print_time(example_board(5)) == 290521


@pytest.mark.parametrize(
    ("block", "expected"),
    [
        pytest.param(1, 662985, id="small board"),
        pytest.param(9, 662985, id="small board where part one left off"),
        pytest.param(7, 2663193, id="larger board"),
    ],
)
def test_part2_adds_up_the_print_time_of_the_single_circuit(block: int, expected: int) -> None:
    assert part2(example(2026, 9, block)) == expected


@pytest.mark.parametrize(
    ("damaged_block", "repaired_block"),
    [
        pytest.param(1, 10, id="small board"),
        pytest.param(7, 11, id="larger board"),
    ],
)
def test_part2_repairs_every_trace_as_the_text_shows(
    damaged_block: int, repaired_block: int
) -> None:
    assert fully_repaired(example_board(damaged_block)) == example_board(repaired_block)
