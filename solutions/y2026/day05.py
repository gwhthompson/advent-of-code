import re
from collections.abc import Callable
from dataclasses import dataclass

from aoc.data import puzzle_input

START_VALUE = 0
PRESS_LIMIT = 3
DISPLAY_DIGITS = 4
DECIMAL_BASE = 10
OCTAL = "oct"
BACKSPACE = "bksp"
MULTIPLY = "*"
DIVIDE = "/"
REPLACE = "->"
BUTTON_LABEL = re.compile(r"\[([^\]]+)\]")


@dataclass(frozen=True)
class Button:
    label: str


type Press = Callable[[Button, int], int]


def buttons_on(text: str) -> list[Button]:
    return [Button(label) for label in BUTTON_LABEL.findall(text)]


def press(button: Button, displayed: int) -> int:
    label = button.label
    if label == OCTAL:
        return int(f"{displayed:o}")
    if label == BACKSPACE:
        return displayed // DECIMAL_BASE
    if label.startswith(MULTIPLY):
        return displayed * int(label.removeprefix(MULTIPLY))
    if label.startswith(DIVIDE):
        return displayed // int(label.removeprefix(DIVIDE))
    if REPLACE in label:
        replaced, replacement = label.split(REPLACE)
        return int(str(displayed).replace(replaced, replacement))
    # Reading the digits back as a number drops the leading zero, so a digit replaces a lone 0.
    return int(f"{displayed}{label}")


def press_on_screen(button: Button, displayed: int) -> int:
    result = press(button, displayed)
    return result if len(str(result)) <= DISPLAY_DIGITS else displayed


def numbers_reachable(buttons: list[Button], press: Press, press_limit: int | None) -> set[int]:
    reached = {START_VALUE}
    newest = {START_VALUE}
    presses = 0
    while newest and presses != press_limit:
        newest = {press(button, displayed) for displayed in newest for button in buttons} - reached
        reached |= newest
        presses += 1
    return reached


def part1(text: str) -> int:
    return sum(numbers_reachable(buttons_on(text), press, PRESS_LIMIT))


def part2(text: str) -> int:
    return sum(numbers_reachable(buttons_on(text), press_on_screen, None))


if __name__ == "__main__":
    text = puzzle_input(2026, 5)
    print(part1(text))
    print(part2(text))
