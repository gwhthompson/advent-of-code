from aoc.data import puzzle_input

ILLEGIBLE = "?"


def positions_by_colour(barcode: str) -> dict[str, int]:
    positions: dict[str, int] = {}
    for position, colour in enumerate(barcode):
        if colour != ILLEGIBLE:
            positions[colour] = positions.get(colour, 0) | (1 << position)
    return positions


# Bit d is set when two known colours d apart differ, so no repeat length dividing d can print both.
def clashing_distances(barcode: str) -> int:
    positions = positions_by_colour(barcode)
    legible = 0
    for colour_positions in positions.values():
        legible |= colour_positions
    clashes = 0
    for colour_positions in positions.values():
        other_colours = legible & ~colour_positions
        remaining = colour_positions
        while remaining:
            lowest = remaining & -remaining
            clashes |= other_colours >> (lowest.bit_length() - 1)
            remaining ^= lowest
    return clashes


def fewest_instructions(barcode: str) -> int:
    clashes = clashing_distances(barcode)
    length = len(barcode)
    for instructions in range(1, length):
        distances = range(instructions, length, instructions)
        if not any(clashes >> distance & 1 for distance in distances):
            return instructions
    return length


def part1(text: str) -> int:
    return sum(fewest_instructions(barcode) for barcode in text.split())


def part2(text: str) -> int:
    return fewest_instructions("".join(text.split()))


if __name__ == "__main__":
    text = puzzle_input(2026, 4)
    print(part1(text))
    print(part2(text))
