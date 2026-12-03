from collections.abc import Iterator
from typing import NamedTuple

from aoc.data import puzzle_input

TREE = "#"


class Tree(NamedTuple):
    x: int
    y: int


class Side(NamedTuple):
    start: Tree
    end: Tree


def trees_on(text: str) -> frozenset[Tree]:
    return frozenset(
        Tree(x, y)
        for y, row in enumerate(text.splitlines())
        for x, position in enumerate(row)
        if position == TREE
    )


# Turning a square's sides a quarter each, exactly one runs right and not up, so none counts twice.
def first_sides(trees: frozenset[Tree]) -> Iterator[Side]:
    for start in trees:
        for end in trees:
            if end.x > start.x and end.y >= start.y:
                yield Side(start, end)


def is_grid_aligned(side: Side) -> bool:
    return side.start.y == side.end.y


def has_square_below(side: Side, trees: frozenset[Tree]) -> bool:
    across = side.end.x - side.start.x
    down = side.end.y - side.start.y
    corner_below_start = Tree(side.start.x - down, side.start.y + across)
    corner_below_end = Tree(side.end.x - down, side.end.y + across)
    return corner_below_start in trees and corner_below_end in trees


def part1(text: str) -> int:
    trees = trees_on(text)
    return sum(
        is_grid_aligned(side) and has_square_below(side, trees) for side in first_sides(trees)
    )


def part2(text: str) -> int:
    trees = trees_on(text)
    return sum(has_square_below(side, trees) for side in first_sides(trees))


if __name__ == "__main__":
    text = puzzle_input(2026, 3)
    print(part1(text))
    print(part2(text))
