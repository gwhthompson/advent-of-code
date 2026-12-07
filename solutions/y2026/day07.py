from fractions import Fraction
from typing import NamedTuple

from aoc.data import puzzle_input

SHOVEL = "SHOVEL"
BARREL_MARK = "X"
NOTHING = Fraction(0)

type Weights = dict[str, Fraction]


class Coordinates(NamedTuple):
    x: Fraction
    y: Fraction


class Instruction(NamedTuple):
    weights: Weights
    total: Coordinates


def coordinates_in(pair: str) -> Coordinates:
    x, y = pair.split(",")
    return Coordinates(Fraction(int(x)), Fraction(int(y)))


def weights_of(location: str, weight: int, others: list[str]) -> Weights:
    weights = {location: Fraction(weight)}
    for other in others:
        weights[other] = weights.get(other, NOTHING) - 1
    return {name: share for name, share in weights.items() if share}


# Every instruction says that a weighted sum of locations comes to known coordinates.
def instruction_in(line: str) -> Instruction:
    location, _, *description = line.split()
    match description:
        case ["at", pair]:
            return Instruction(weights_of(location, 1, []), coordinates_in(pair))
        case ["between", one_end, "and", other_end]:
            return Instruction(weights_of(location, 2, [one_end, other_end]), coordinates_in("0,0"))
        case [offset, "from", start]:
            return Instruction(weights_of(location, 1, [start]), coordinates_in(offset))
        case _:
            raise ValueError(line)


def instructions_in(text: str) -> list[Instruction]:
    return [instruction_in(line) for line in text.splitlines()]


def with_location_removed(
    instruction: Instruction, location: str, defining: Instruction
) -> Instruction:
    share = instruction.weights.get(location, NOTHING)
    if not share:
        return instruction
    weights = {
        name: instruction.weights.get(name, NOTHING) - share * defining.weights.get(name, NOTHING)
        for name in instruction.weights | defining.weights
    }
    return Instruction(
        {name: weight for name, weight in weights.items() if weight},
        Coordinates(
            instruction.total.x - share * defining.total.x,
            instruction.total.y - share * defining.total.y,
        ),
    )


def scaled_to_define(instruction: Instruction, location: str) -> Instruction:
    scale = instruction.weights[location]
    return Instruction(
        {name: weight / scale for name, weight in instruction.weights.items()},
        Coordinates(instruction.total.x / scale, instruction.total.y / scale),
    )


# Following one instruction at a time cannot reach the barrel, so they are solved together.
def locations_fixed_by(instructions: list[Instruction]) -> dict[str, Coordinates]:
    defined: dict[str, Instruction] = {}
    for instruction in instructions:
        remaining = instruction
        for location in instruction.weights:
            if location in defined:
                remaining = with_location_removed(remaining, location, defined[location])
        if not remaining.weights:
            continue
        location = next(iter(remaining.weights))
        defining = scaled_to_define(remaining, location)
        defined = {
            name: with_location_removed(earlier, location, defining)
            for name, earlier in defined.items()
        }
        defined[location] = defining
    return {
        name: defining.total for name, defining in defined.items() if len(defining.weights) == 1
    }


def coordinates_of(text: str, location: str) -> str:
    coordinates = locations_fixed_by(instructions_in(text))[location]
    return f"{coordinates.x},{coordinates.y}"


def part1(text: str) -> str:
    return coordinates_of(text, SHOVEL)


def part2(text: str) -> str:
    return coordinates_of(text, BARREL_MARK)


if __name__ == "__main__":
    text = puzzle_input(2026, 7)
    print(part1(text))
    print(part2(text))
