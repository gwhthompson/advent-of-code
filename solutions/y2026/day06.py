from collections import defaultdict, deque
from typing import NamedTuple

from aoc.data import puzzle_input

CORNER_WIRE_COUNT = 2
SOUGHT_LIGHT = 2026


class Position(NamedTuple):
    x: int
    y: int


class Orientation(NamedTuple):
    flipped_on_diagonal: bool
    x_sign: int
    y_sign: int


type Wires = dict[int, set[int]]
type Layout = dict[int, Position]

KNOWN_POSITIONS: Layout = {1: Position(47, 30), 2: Position(29, 59), 3: Position(56, 35)}
ORIENTATIONS = [
    Orientation(flipped_on_diagonal, x_sign, y_sign)
    for flipped_on_diagonal in (False, True)
    for x_sign in (1, -1)
    for y_sign in (1, -1)
]


def wires_in(text: str) -> Wires:
    wires: Wires = defaultdict(set)
    for line in text.splitlines():
        light, connected = line.split("-")
        for other in connected.split(","):
            wires[int(light)].add(int(other))
            wires[int(other)].add(int(light))
    return wires


def corners_of(wires: Wires) -> list[int]:
    return [light for light, connected in wires.items() if len(connected) == CORNER_WIRE_COUNT]


def steps_from(wires: Wires, start: int) -> dict[int, int]:
    steps = {start: 0}
    reached = deque([start])
    while reached:
        light = reached.popleft()
        for other in wires[light]:
            if other not in steps:
                steps[other] = steps[light] + 1
                reached.append(other)
    return steps


def laid_out(wires: Wires) -> Layout:
    corners = corners_of(wires)
    from_corner = steps_from(wires, corners[0])
    grid_span = max(from_corner.values()) // 2
    next_corner = next(corner for corner in corners if from_corner[corner] == grid_span)
    from_next_corner = steps_from(wires, next_corner)
    # A light at x,y is x+y steps from one corner and span-x+y from the next, which gives x and y.
    return {
        light: Position(
            (from_corner[light] - from_next_corner[light] + grid_span) // 2,
            (from_corner[light] + from_next_corner[light] - grid_span) // 2,
        )
        for light in wires
    }


def turned(position: Position, orientation: Orientation) -> Position:
    across, down = position.x, position.y
    if orientation.flipped_on_diagonal:
        across, down = down, across
    return Position(orientation.x_sign * across, orientation.y_sign * down)


def placed(layout: Layout, orientation: Orientation, known_positions: Layout) -> Layout:
    turned_layout = {light: turned(position, orientation) for light, position in layout.items()}
    fixed_light = min(known_positions)
    shift_x = known_positions[fixed_light].x - turned_layout[fixed_light].x
    shift_y = known_positions[fixed_light].y - turned_layout[fixed_light].y
    return {
        light: Position(position.x + shift_x, position.y + shift_y)
        for light, position in turned_layout.items()
    }


def position_once_oriented(text: str, known_positions: Layout, sought_light: int) -> Position:
    layout = laid_out(wires_in(text))
    return next(
        placement[sought_light]
        for placement in (
            placed(layout, orientation, known_positions) for orientation in ORIENTATIONS
        )
        if all(placement[light] == position for light, position in known_positions.items())
    )


def part1(text: str) -> int:
    wires = wires_in(text)
    from_corners = [steps_from(wires, corner) for corner in corners_of(wires)]
    return next(light for light in wires if len({steps[light] for steps in from_corners}) == 1)


def part2(text: str) -> str:
    position = position_once_oriented(text, KNOWN_POSITIONS, SOUGHT_LIGHT)
    return f"{position.x},{position.y}"


if __name__ == "__main__":
    text = puzzle_input(2026, 6)
    print(part1(text))
    print(part2(text))
