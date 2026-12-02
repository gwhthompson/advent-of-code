from collections import Counter

from aoc.data import puzzle_input

COLOURS = "roygbv"
STARTING_COLOUR = "r"


def instructions(text: str) -> str:
    return text.strip()


def distance_to_next(current_colour: str, instructed_colour: str) -> int:
    waypoints_ahead = COLOURS.index(instructed_colour) - COLOURS.index(current_colour)
    return (waypoints_ahead - 1) % len(COLOURS) + 1


def part1(text: str) -> int:
    current_colour = STARTING_COLOUR
    total_distance = 0
    for instructed_colour in instructions(text):
        total_distance += distance_to_next(current_colour, instructed_colour)
        current_colour = instructed_colour
    return total_distance


def part2(text: str) -> int:
    instructions_left = Counter(instructions(text))
    current_colour = STARTING_COLOUR
    total_distance = 0
    while instructions_left:
        distance, furthest_colour = max(
            (distance_to_next(current_colour, colour), colour) for colour in instructions_left
        )
        total_distance += distance
        current_colour = furthest_colour
        instructions_left[furthest_colour] -= 1
        if instructions_left[furthest_colour] == 0:
            del instructions_left[furthest_colour]
    return total_distance


if __name__ == "__main__":
    text = puzzle_input(2026, 2)
    print(part1(text))
    print(part2(text))
