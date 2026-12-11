from typing import NamedTuple

import pytest

from aoc.data import example, puzzle_input
from solutions.y2026.day11 import ITEM_NUMBER, Instruction, parse, part1, part2, run, step

SEARCHED_LOCATIONS = range(-20000, 20000)


class Stretch(NamedTuple):
    first: int
    last: int


def before_running(instruction: Instruction, stretch: Stretch) -> Stretch:
    if instruction.subtracts:
        first = instruction.operand - stretch.last
        last = instruction.operand - stretch.first
    else:
        first = stretch.first - instruction.operand
        last = stretch.last - instruction.operand
    if instruction.comparison == "<":
        return Stretch(first, min(last, instruction.limit - 1))
    if instruction.comparison == ">":
        return Stretch(max(first, instruction.limit + 1), last)
    return Stretch(first, last)


def before_skipping(instruction: Instruction, stretch: Stretch) -> Stretch:
    if instruction.comparison == "<":
        return Stretch(max(stretch.first, instruction.limit), stretch.last)
    if instruction.comparison == ">":
        return Stretch(stretch.first, min(stretch.last, instruction.limit))
    return Stretch(1, 0)


def joined(stretches: list[Stretch]) -> list[Stretch]:
    whole: list[Stretch] = []
    for stretch in sorted(stretches):
        if stretch.first > stretch.last:
            continue
        if whole and stretch.first == whole[-1].last + 1:
            whole[-1] = Stretch(whole[-1].first, stretch.last)
        else:
            whole.append(stretch)
    return whole


def locations_found_by_running_backwards(text: str) -> int:
    stretches = [Stretch(ITEM_NUMBER, ITEM_NUMBER)]
    for instruction in reversed(parse(text)):
        ran = [before_running(instruction, stretch) for stretch in stretches]
        skipped = [before_skipping(instruction, stretch) for stretch in stretches]
        stretches = joined(ran + skipped)
    return sum(stretch.last - stretch.first + 1 for stretch in stretches)


def test_part1_locates_item_2026_in_the_example_software() -> None:
    assert part1(example(2026, 11, 1)) == 3545


@pytest.mark.parametrize(
    ("instruction", "accumulator", "expected"),
    [
        pytest.param(Instruction(False, -3, None, 0), 11, 8, id="adds a negative number"),
        pytest.param(Instruction(True, 93, None, 0), 8, 85, id="subtracts from a number"),
        pytest.param(Instruction(False, 10, "<", 100), 90, 100, id="runs while below the limit"),
        pytest.param(Instruction(False, 10, "<", 100), 100, 100, id="skips at the limit"),
    ],
)
def test_part1_runs_one_instruction_as_the_text_describes(
    instruction: Instruction, accumulator: int, expected: int
) -> None:
    assert step(instruction, accumulator) == expected


def test_part1_reads_a_conditional_subtraction() -> None:
    assert parse(example(2026, 11, 1))[2] == Instruction(True, 2109, ">", 1055)


def test_part2_counts_the_locations_holding_item_2026_in_the_example() -> None:
    assert part2(example(2026, 11, 1)) == 40


def test_part2_trying_every_nearby_location_finds_the_ones_the_text_lists() -> None:
    instructions = parse(example(2026, 11, 1))
    listed = [int(number) for number in example(2026, 11, 2).replace(",", " ").split()]
    assert [
        location for location in SEARCHED_LOCATIONS if run(instructions, location) == ITEM_NUMBER
    ] == listed


def test_part2_agrees_with_running_the_software_backwards_on_the_real_input() -> None:
    text = puzzle_input(2026, 11)
    assert part2(text) == locations_found_by_running_backwards(text)
