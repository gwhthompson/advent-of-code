from aoc.data import example
from solutions.y2026.day01 import least_common_ids, most_common_ids, part1, part2


def test_part1_finds_the_three_most_common_ids() -> None:
    assert set(most_common_ids(example(2026, 1, 1))) == {76, 57, 43}


def test_part1_multiplies_the_three_most_common_ids() -> None:
    assert part1(example(2026, 1, 1)) == 186276


def test_part2_finds_the_three_least_common_ids() -> None:
    assert set(least_common_ids(example(2026, 1, 1))) == {45, 78, 55}


def test_part2_multiplies_the_three_least_common_ids() -> None:
    assert part2(example(2026, 1, 1)) == 193050
