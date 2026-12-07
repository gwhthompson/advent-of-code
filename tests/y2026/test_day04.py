import random

import pytest

from aoc.data import example
from solutions.y2026.day04 import ILLEGIBLE, fewest_instructions, part1, part2


def barcode_on_line(line: int) -> str:
    return example(2026, 4, 1).splitlines()[line]


def prints_barcode(instructions: int, barcode: str) -> bool:
    first_colours: dict[int, str] = {}
    for position, colour in enumerate(barcode):
        if colour == ILLEGIBLE:
            continue
        if first_colours.setdefault(position % instructions, colour) != colour:
            return False
    return True


def fewest_instructions_by_trying_each(barcode: str) -> int:
    return next(
        instructions
        for instructions in range(1, len(barcode) + 1)
        if prints_barcode(instructions, barcode)
    )


@pytest.mark.parametrize(
    ("line", "instructions"),
    [
        pytest.param(0, 3, id="a fully legible repeating barcode"),
        pytest.param(1, 2, id="an illegible first colour"),
        pytest.param(2, 5, id="a barcode needing five instructions"),
        pytest.param(3, 4, id="a barcode needing four instructions"),
        pytest.param(4, 1, id="a single known colour"),
        pytest.param(5, 1, id="a fully illegible barcode"),
    ],
)
def test_part1_counts_the_fewest_instructions_for_one_barcode(line: int, instructions: int) -> None:
    assert part1(barcode_on_line(line)) == instructions


def test_part1_totals_the_instructions_for_every_barcode() -> None:
    assert part1(example(2026, 4, 1)) == 16


@pytest.mark.parametrize(
    "document",
    [
        pytest.param(example(2026, 4, 2), id="the document with newlines"),
        pytest.param(example(2026, 4, 3), id="the newlines already removed"),
    ],
)
def test_part2_treats_the_whole_document_as_one_barcode(document: str) -> None:
    assert part2(document) == 16


@pytest.mark.parametrize(
    "colours",
    [
        pytest.param("r?", id="one colour"),
        pytest.param("rg?", id="two colours"),
        pytest.param("roygbv?", id="all six colours"),
        pytest.param("rgb??????", id="mostly illegible"),
    ],
)
def test_fewest_instructions_agrees_with_trying_each_count(colours: str) -> None:
    generator = random.Random(colours)
    barcodes = [
        "".join(generator.choice(colours) for _ in range(generator.randint(1, 40)))
        for _ in range(500)
    ]
    assert [fewest_instructions(barcode) for barcode in barcodes] == [
        fewest_instructions_by_trying_each(barcode) for barcode in barcodes
    ]
