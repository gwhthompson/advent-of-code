import heapq
from collections import deque
from itertools import batched
from typing import NamedTuple

from aoc.data import puzzle_input

WORKSHOP_ROOM = "T"
EXPANSIONS = 8
EMPTY = "."


class Side(NamedTuple):
    down: int
    right: int


NORTH = Side(-1, 0)
EAST = Side(0, 1)
SOUTH = Side(1, 0)
WEST = Side(0, -1)
SIDES = (NORTH, EAST, SOUTH, WEST)


class Room(NamedTuple):
    template: list[str]
    shape: list[str]


class Cell(NamedTuple):
    row: int
    column: int


class Doorway(NamedTuple):
    side: Side
    rooms_along: int


class PlacedDoorway(NamedTuple):
    row: int
    column: int
    doorway: Doorway


type Walks = dict[Doorway, dict[Doorway, int]]
type Paths = dict[PlacedDoorway, dict[PlacedDoorway, int]]


def parse(text: str) -> dict[str, Room]:
    paragraphs = [paragraph.split() for paragraph in text.strip().split("\n\n")]
    return {
        heading[-1].strip('":'): Room(template, shape)
        for heading, template, shape in batched(paragraphs, 3, strict=True)
    }


# Every opening sits in the middle of its wall, so the doorways of adjacent rooms always meet.
def opening(side: Side, width: int) -> Cell:
    middle = width // 2
    return Cell(middle + side.down * middle, middle + side.right * middle)


def steps_inside(shape: list[str], start: Cell) -> dict[Cell, int]:
    steps = {start: 0}
    frontier = deque([start])
    while frontier:
        cell = frontier.popleft()
        for side in SIDES:
            beside = Cell(cell.row + side.down, cell.column + side.right)
            if (
                0 <= beside.row < len(shape)
                and 0 <= beside.column < len(shape)
                and shape[beside.row][beside.column] == EMPTY
                and beside not in steps
            ):
                steps[beside] = steps[cell] + 1
                frontier.append(beside)
    return steps


# A doorway that reaches no other is a dead end, and without those a room of any size keeps four.
def without_dead_ends(walks: Walks) -> Walks:
    return {doorway: reached for doorway, reached in walks.items() if len(reached) > 1}


def mundane_walks(shape: list[str]) -> Walks:
    openings = {Doorway(side, 0): opening(side, len(shape)) for side in SIDES}
    walks: Walks = {}
    for doorway, cell in openings.items():
        steps = steps_inside(shape, cell)
        walks[doorway] = {
            other: steps[there] for other, there in openings.items() if there in steps
        }
    return without_dead_ends(walks)


def facing(placed: PlacedDoorway) -> PlacedDoorway:
    side = placed.doorway.side
    return PlacedDoorway(
        placed.row + side.down,
        placed.column + side.right,
        Doorway(Side(-side.down, -side.right), placed.doorway.rooms_along),
    )


def fewest_steps_from(paths: Paths, start: PlacedDoorway) -> dict[PlacedDoorway, int]:
    fewest = {start: 0}
    queue = [(0, start)]
    while queue:
        steps, placed = heapq.heappop(queue)
        if steps > fewest[placed]:
            continue
        for onward, extra in paths[placed].items():
            if onward not in fewest or steps + extra < fewest[onward]:
                fewest[onward] = steps + extra
                heapq.heappush(queue, (steps + extra, onward))
    return fewest


def recursive_walks(template: list[str], inner_walks: dict[str, Walks], inner_width: int) -> Walks:
    paths: Paths = {}
    for row, names in enumerate(template):
        for column, name in enumerate(names):
            for doorway, reached in inner_walks[name].items():
                paths[PlacedDoorway(row, column, doorway)] = {
                    PlacedDoorway(row, column, other): steps for other, steps in reached.items()
                }
    outer: dict[PlacedDoorway, Doorway] = {}
    for placed, onward in paths.items():
        opposite = facing(placed)
        side, rooms_along = placed.doorway
        if opposite in paths:
            onward[opposite] = 1
        elif not (0 <= opposite.row < len(template) and 0 <= opposite.column < len(template)):
            position = placed.column if side.right == 0 else placed.row
            outer[placed] = Doorway(side, position * inner_width + rooms_along)
    walks: Walks = {}
    for placed, doorway in outer.items():
        fewest = fewest_steps_from(paths, placed)
        walks[doorway] = {outer[there]: steps for there, steps in fewest.items() if there in outer}
    return without_dead_ends(walks)


def fewest_steps(text: str, expansions: int) -> int:
    rooms = parse(text)
    walks = {name: mundane_walks(room.shape) for name, room in rooms.items()}
    width = 1
    for _ in range(expansions + 1):
        walks = {name: recursive_walks(room.template, walks, width) for name, room in rooms.items()}
        width *= len(rooms[WORKSHOP_ROOM].template)
    return min(
        steps
        for doorway, reached in walks[WORKSHOP_ROOM].items()
        if doorway.side == WEST
        for other, steps in reached.items()
        if other.side == EAST
    )


def part1(text: str) -> int:
    return fewest_steps(text, EXPANSIONS)


if __name__ == "__main__":
    print(part1(puzzle_input(2026, 12)))
