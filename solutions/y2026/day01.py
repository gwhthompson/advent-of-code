from collections import Counter
from math import prod

from aoc.data import puzzle_input

KINDS_SOUGHT = 3


def container_ids(text: str) -> list[int]:
    return [int(line) for line in text.split()]


def ids_from_most_to_least_common(text: str) -> list[int]:
    containers_per_id = Counter(container_ids(text))
    return [container_id for container_id, _ in containers_per_id.most_common()]


def most_common_ids(text: str) -> list[int]:
    return ids_from_most_to_least_common(text)[:KINDS_SOUGHT]


def least_common_ids(text: str) -> list[int]:
    return ids_from_most_to_least_common(text)[-KINDS_SOUGHT:]


def part1(text: str) -> int:
    return prod(most_common_ids(text))


def part2(text: str) -> int:
    return prod(least_common_ids(text))


if __name__ == "__main__":
    text = puzzle_input(2026, 1)
    print(part1(text))
    print(part2(text))
