import pytest

from aoc.data import example
from solutions.y2026.day03 import part1, part2


@pytest.mark.parametrize(
    ("forest_map", "squares"),
    [
        pytest.param(example(2026, 3, 1), 1, id="a square spanning the whole map"),
        pytest.param(example(2026, 3, 2), 1, id="a square off to one side"),
        pytest.param(example(2026, 3, 3), 1, id="the smallest square"),
        pytest.param(example(2026, 3, 4), 1, id="a square among stray trees"),
        pytest.param(example(2026, 3, 5), 2, id="a square inside another"),
        pytest.param(example(2026, 3, 6), 2, id="two squares sharing a corner"),
        pytest.param(example(2026, 3, 7), 2, id="two overlapping squares"),
        pytest.param(example(2026, 3, 8), 2, id="two separate small squares"),
        pytest.param(example(2026, 3, 9), 5, id="four small squares and one large"),
        pytest.param(example(2026, 3, 10), 30, id="a map full of trees"),
    ],
)
def test_part1_counts_the_squares_with_a_tree_at_each_corner(forest_map: str, squares: int) -> None:
    assert part1(forest_map) == squares


@pytest.mark.parametrize(
    ("forest_map", "squares"),
    [
        pytest.param(example(2026, 3, 11), 1, id="a grid-aligned square"),
        pytest.param(example(2026, 3, 12), 1, id="a slightly rotated square"),
        pytest.param(example(2026, 3, 13), 1, id="a square standing on a corner"),
        pytest.param(example(2026, 3, 14), 1, id="a rotated square on a larger map"),
        pytest.param(example(2026, 3, 15), 6, id="a grid-aligned lattice of trees"),
        pytest.param(example(2026, 3, 16), 6, id="a rotated lattice of trees"),
        pytest.param(example(2026, 3, 17), 5, id="squares among stray trees"),
        pytest.param(example(2026, 3, 18), 196, id="a map full of trees"),
    ],
)
def test_part2_counts_the_squares_at_any_rotation(forest_map: str, squares: int) -> None:
    assert part2(forest_map) == squares
