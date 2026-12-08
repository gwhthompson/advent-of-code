from dataclasses import dataclass
from math import isqrt

from aoc.data import puzzle_input

START_SHIFT = 100_000_000_000_000


@dataclass(frozen=True)
class Parameters:
    seed: str
    password_start: int
    password_length: int


def parameters_in(text: str) -> Parameters:
    seed, start, length = (line.split(": ")[1] for line in text.strip().splitlines())
    return Parameters(seed, int(start), int(length))


def letters_added_before(step: int) -> int:
    return step * (step - 1) // 2


def step_that_added(letters_after_seed: int) -> int:
    return (isqrt(8 * letters_after_seed + 1) + 1) // 2


def letter_at(seed: str, index: int) -> str:
    # A step copies from about twice the square root of where it writes, so the walk back is short.
    while index >= len(seed):
        letters_after_seed = index - len(seed)
        step = step_that_added(letters_after_seed)
        place_in_copy = letters_after_seed - letters_added_before(step)
        last_index_copied = 2 * step - 2
        index = last_index_copied - place_in_copy
    return seed[index]


def password(parameters: Parameters, start_shift: int) -> str:
    first_index = parameters.password_start + start_shift - 1
    indexes = range(first_index, first_index + parameters.password_length)
    return "".join(letter_at(parameters.seed, index) for index in indexes)


def part1(text: str) -> str:
    return password(parameters_in(text), 0)


def part2(text: str) -> str:
    return password(parameters_in(text), START_SHIFT)


if __name__ == "__main__":
    text = puzzle_input(2026, 8)
    print(part1(text))
    print(part2(text))
