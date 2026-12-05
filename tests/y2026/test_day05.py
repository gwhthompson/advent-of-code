from typing import NamedTuple

import pytest

from aoc.data import example, inline_example
from solutions.y2026.day05 import (
    PRESS_LIMIT,
    START_VALUE,
    buttons_on,
    numbers_reachable,
    part1,
    part2,
    press,
    press_on_screen,
)


class Listing(NamedTuple):
    number: int
    method: str


def listings() -> list[Listing]:
    return [
        Listing(int(number), method)
        for number, method in (line.split(": ") for line in example(2026, 5, 2).splitlines())
    ]


@pytest.mark.parametrize(
    ("button_text", "displayed", "result"),
    [
        pytest.param(inline_example(2026, 5, 1), 0, 3, id="a digit replaces zero"),
        pytest.param(inline_example(2026, 5, 1), 3, 33, id="a digit is appended"),
        pytest.param(inline_example(2026, 5, 2), 0, 0, id="zero multiplied stays zero"),
        pytest.param(inline_example(2026, 5, 2), 123, 1353, id="a multiplication"),
        pytest.param(inline_example(2026, 5, 3), 118, 16, id="a division rounds down"),
        pytest.param(inline_example(2026, 5, 3), 16, 2, id="a second division"),
        pytest.param(inline_example(2026, 5, 4), 101, 808, id="every instance is replaced"),
        pytest.param(inline_example(2026, 5, 5), 0, 8, id="zero itself is replaced"),
        pytest.param(inline_example(2026, 5, 6), 123, 173, id="octal digits"),
        pytest.param(inline_example(2026, 5, 6), 173, 255, id="octal digits again"),
        pytest.param(inline_example(2026, 5, 7), 26, 2, id="backspace drops a digit"),
        pytest.param(inline_example(2026, 5, 7), 2, 0, id="backspace on one digit"),
        pytest.param(inline_example(2026, 5, 7), 0, 0, id="backspace on zero"),
    ],
)
def test_part1_presses_a_button(button_text: str, displayed: int, result: int) -> None:
    (button,) = buttons_on(button_text)
    assert press(button, displayed) == result


def test_part1_reaches_exactly_the_listed_numbers() -> None:
    buttons = buttons_on(example(2026, 5, 1))
    listed = {listing.number for listing in listings()}
    assert numbers_reachable(buttons, press, PRESS_LIMIT) == listed


@pytest.mark.parametrize(
    "listing",
    [pytest.param(listing, id=f"the method listed for {listing.number}") for listing in listings()],
)
def test_part1_follows_a_listed_method_to_its_number(listing: Listing) -> None:
    displayed = START_VALUE
    for button in buttons_on(listing.method):
        displayed = press(button, displayed)
    assert displayed == listing.number


def test_part1_sums_the_numbers_within_three_presses() -> None:
    assert part1(example(2026, 5, 1)) == 4268


@pytest.mark.parametrize(
    ("button_text", "displayed", "result"),
    [
        pytest.param(inline_example(2026, 5, 8), 4096, 8192, id="a result that fits"),
        pytest.param(inline_example(2026, 5, 8), 8192, 8192, id="a result too long does nothing"),
    ],
)
def test_part2_presses_a_button_on_a_four_digit_screen(
    button_text: str, displayed: int, result: int
) -> None:
    (button,) = buttons_on(button_text)
    assert press_on_screen(button, displayed) == result


def test_part2_sums_the_numbers_within_any_number_of_presses() -> None:
    assert part2(example(2026, 5, 1)) == 35332647
