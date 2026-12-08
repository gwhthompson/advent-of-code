from typing import NamedTuple

import pytest

from aoc.data import example, puzzle_input
from solutions.y2026.day08 import letter_at, parameters_in, part1, part2

STEPS_WALKED_THROUGH = 11


class WalkthroughStep(NamedTuple):
    before: str
    after: str


def walkthrough_step(step: int) -> WalkthroughStep:
    lines = example(2026, 8, 2).strip().split("\n\n")[step - 1].splitlines()
    return WalkthroughStep(before=lines[1], after=lines[3])


def extended_by_copying(string: str, step: int) -> str:
    return string + string[step - 1 : 2 * step - 1][::-1]


def password_read_from_the_whole_string(text: str) -> str:
    parameters = parameters_in(text)
    end = parameters.password_start - 1 + parameters.password_length
    string = parameters.seed
    step = 1
    while len(string) < end:
        string = extended_by_copying(string, step)
        step += 1
    return string[parameters.password_start - 1 : end]


def letters_found_one_at_a_time(seed: str, count: int) -> str:
    return "".join(letter_at(seed, index) for index in range(count))


def test_part1_reads_the_password_out_of_the_extended_string() -> None:
    assert part1(example(2026, 8, 1)) == "dceacbed"


@pytest.mark.parametrize(
    "step",
    [pytest.param(step, id=f"step {step}") for step in range(1, STEPS_WALKED_THROUGH + 1)],
)
def test_part1_finds_every_letter_of_the_string_after_each_walkthrough_step(step: int) -> None:
    seed = walkthrough_step(1).before
    after = walkthrough_step(step).after
    assert letters_found_one_at_a_time(seed, len(after)) == after


@pytest.mark.parametrize(
    "step",
    [pytest.param(step, id=f"step {step}") for step in range(1, STEPS_WALKED_THROUGH + 1)],
)
def test_part1_building_the_string_copies_as_each_walkthrough_step_does(step: int) -> None:
    walked = walkthrough_step(step)
    assert extended_by_copying(walked.before, step) == walked.after


def test_part1_agrees_with_building_the_whole_string_on_the_real_input() -> None:
    text = puzzle_input(2026, 8)
    assert part1(text) == password_read_from_the_whole_string(text)


def test_part2_reads_the_password_from_far_along_the_string() -> None:
    assert part2(example(2026, 8, 4)) == "edebcaac"
