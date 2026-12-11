import math
import re
from collections import Counter
from itertools import pairwise
from typing import NamedTuple

from aoc.data import puzzle_input

ITEM_NUMBER = 2026

INSTRUCTION = re.compile(
    r"acc = (?:acc \+ (?P<added>-?\d+)|(?P<subtracted_from>-?\d+) - acc)"
    r"(?: if acc (?P<comparison>[<>]) (?P<limit>-?\d+))?$"
)


class Instruction(NamedTuple):
    subtracts: bool
    operand: int
    comparison: str | None
    limit: int


# Bounds are exact ints, except an open end, which is a float infinity.
class Span(NamedTuple):
    lowest: float
    highest: float
    locations: int


EVERY_ACCUMULATOR = Span(-math.inf, math.inf, 1)
NO_ACCUMULATOR = Span(1, 0, 0)


def parse(text: str) -> list[Instruction]:
    instructions = []
    for line in text.strip().splitlines():
        found = INSTRUCTION.match(line.strip())
        if found is None:
            raise ValueError(line)
        subtracts = found["subtracted_from"] is not None
        operand = int(found["subtracted_from"] if subtracts else found["added"])
        instructions.append(
            Instruction(subtracts, operand, found["comparison"], int(found["limit"] or 0))
        )
    return instructions


def step(instruction: Instruction, accumulator: int) -> int:
    if instruction.comparison == "<" and accumulator >= instruction.limit:
        return accumulator
    if instruction.comparison == ">" and accumulator <= instruction.limit:
        return accumulator
    if instruction.subtracts:
        return instruction.operand - accumulator
    return accumulator + instruction.operand


def run(instructions: list[Instruction], accumulator: int) -> int:
    for instruction in instructions:
        accumulator = step(instruction, accumulator)
    return accumulator


def running_part(instruction: Instruction, span: Span) -> Span:
    if instruction.comparison == "<":
        return span._replace(highest=min(span.highest, instruction.limit - 1))
    if instruction.comparison == ">":
        return span._replace(lowest=max(span.lowest, instruction.limit + 1))
    return span


def skipped_part(instruction: Instruction, span: Span) -> Span:
    if instruction.comparison == "<":
        return span._replace(lowest=max(span.lowest, instruction.limit))
    if instruction.comparison == ">":
        return span._replace(highest=min(span.highest, instruction.limit))
    return NO_ACCUMULATOR


def moved(instruction: Instruction, span: Span) -> Span:
    if instruction.subtracts:
        return Span(
            instruction.operand - span.highest, instruction.operand - span.lowest, span.locations
        )
    return Span(
        span.lowest + instruction.operand, span.highest + instruction.operand, span.locations
    )


def flattened(spans: list[Span]) -> list[Span]:
    changes: Counter[float] = Counter()
    for span in spans:
        if span.lowest <= span.highest:
            changes[span.lowest] += span.locations
            changes[span.highest + 1] -= span.locations
    flat = []
    locations = 0
    for lowest, following in pairwise(sorted(changes)):
        locations += changes[lowest]
        flat.append(Span(lowest, following - 1, locations))
    return [span for span in flat if span.locations]


def after(instruction: Instruction, spans: list[Span]) -> list[Span]:
    skipped = [skipped_part(instruction, span) for span in spans]
    ran = [moved(instruction, running_part(instruction, span)) for span in spans]
    return flattened(skipped + ran)


def locations_reaching(instructions: list[Instruction], accumulator: int) -> int:
    spans = [EVERY_ACCUMULATOR]
    for instruction in instructions:
        spans = after(instruction, spans)
    return sum(span.locations for span in spans if span.lowest <= accumulator <= span.highest)


def part1(text: str) -> int:
    return run(parse(text), ITEM_NUMBER)


def part2(text: str) -> int:
    return locations_reaching(parse(text), ITEM_NUMBER)


if __name__ == "__main__":
    software = puzzle_input(2026, 11)
    print(part1(software))
    print(part2(software))
