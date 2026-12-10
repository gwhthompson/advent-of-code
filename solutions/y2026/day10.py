import sys
from collections import defaultdict, deque
from collections.abc import Iterable, Sequence
from dataclasses import dataclass
from heapq import heappop, heappush
from itertools import accumulate, combinations, product
from math import prod
from operator import mul
from typing import NamedTuple

from aoc.data import puzzle_input

CRYSTAL = "#"
ROBOT = "@"
SHELTER = "S"
LARGEST_TABLE = 20000
NEVER = sys.maxsize

type Positions = tuple[int, ...]


class Direction(NamedTuple):
    down: int
    right: int


UP = Direction(-1, 0)
DOWN = Direction(1, 0)
LEFT = Direction(0, -1)
RIGHT = Direction(0, 1)
DIRECTIONS = (UP, DOWN, LEFT, RIGHT)


class Tile(NamedTuple):
    row: int
    column: int

    def towards(self, direction: Direction) -> "Tile":
        return Tile(self.row + direction.down, self.column + direction.right)


@dataclass(frozen=True)
class Region:
    rows: tuple[str, ...]

    def at(self, tile: Tile) -> str:
        return self.rows[tile.row][tile.column]

    def tiles_showing(self, wanted: str) -> list[Tile]:
        return [
            Tile(row, column)
            for row, shown in enumerate(self.rows)
            for column, character in enumerate(shown)
            if character == wanted
        ]


@dataclass(frozen=True)
class Area:
    tiles: tuple[Tile, ...]
    tile_after: dict[Direction, tuple[int, ...]]
    robot: int
    shelter: int


@dataclass(frozen=True)
class GroupTable:
    members: tuple[int, ...]
    place_values: tuple[int, ...]
    instructions_left: dict[int, int]

    def left_from(self, positions: Positions) -> int:
        code = sum(
            positions[robot] * place
            for robot, place in zip(self.members, self.place_values, strict=True)
        )
        return self.instructions_left.get(code, NEVER)


class Candidate(NamedTuple):
    at_least: int
    sent: int
    positions: Positions


def regions_in(text: str) -> list[Region]:
    return [Region(tuple(block.splitlines())) for block in text.strip("\n").split("\n\n")]


def area_around(region: Region, robot: Tile) -> Area:
    number_of = {robot: 0}
    unvisited = deque([robot])
    while unvisited:
        tile = unvisited.popleft()
        for direction in DIRECTIONS:
            neighbour = tile.towards(direction)
            if region.at(neighbour) != CRYSTAL and neighbour not in number_of:
                number_of[neighbour] = len(number_of)
                unvisited.append(neighbour)
    # Every robot is walled in with one shelter of its own, so robots never meet.
    (only_robot,) = [number for tile, number in number_of.items() if region.at(tile) == ROBOT]
    (shelter,) = [number for tile, number in number_of.items() if region.at(tile) == SHELTER]
    tile_after = {
        direction: tuple(
            number_of.get(tile.towards(direction), number) for tile, number in number_of.items()
        )
        for direction in DIRECTIONS
    }
    return Area(tuple(number_of), tile_after, only_robot, shelter)


def areas_of(region: Region) -> list[Area]:
    return [area_around(region, robot) for robot in region.tiles_showing(ROBOT)]


def after_broadcast(areas: Sequence[Area], positions: Positions, direction: Direction) -> Positions:
    return tuple(
        area.tile_after[direction][tile] for area, tile in zip(areas, positions, strict=True)
    )


def group_table(areas: Sequence[Area], members: tuple[int, ...]) -> GroupTable:
    group = [areas[robot] for robot in members]
    sizes = [len(area.tiles) for area in group]
    place_values = tuple(accumulate(sizes[:-1], mul, initial=1))

    def code_of(tiles: Iterable[int]) -> int:
        return sum(tile * place for tile, place in zip(tiles, place_values, strict=True))

    codes_before: defaultdict[int, list[int]] = defaultdict(list)
    for tiles in product(*(range(size) for size in sizes)):
        for direction in DIRECTIONS:
            codes_before[code_of(after_broadcast(group, tiles, direction))].append(code_of(tiles))
    all_sheltered = code_of(area.shelter for area in group)
    instructions_left = {all_sheltered: 0}
    unvisited = deque([all_sheltered])
    while unvisited:
        code = unvisited.popleft()
        for before in codes_before[code]:
            if before not in instructions_left:
                instructions_left[before] = instructions_left[code] + 1
                unvisited.append(before)
    return GroupTable(members, place_values, instructions_left)


def instructions_per_robot(region: Region) -> list[int]:
    areas = areas_of(region)
    start = tuple(area.robot for area in areas)
    return [group_table(areas, (robot,)).left_from(start) for robot in range(len(areas))]


def fewest_instructions(region: Region) -> int:
    return sum(instructions_per_robot(region))


def group_size(areas: Sequence[Area]) -> int:
    largest_area = max(len(area.tiles) for area in areas)
    size = 1
    while size < len(areas) and largest_area ** (size + 1) <= LARGEST_TABLE:
        size += 1
    return size


def fewest_broadcast_instructions(region: Region) -> int:
    areas = areas_of(region)
    tables = [
        group_table(areas, members)
        for members in combinations(range(len(areas)), group_size(areas))
    ]
    start = tuple(area.robot for area in areas)
    all_sheltered = tuple(area.shelter for area in areas)
    fewest_sent = {start: 0}
    candidates = [Candidate(max(table.left_from(start) for table in tables), 0, start)]
    while candidates:
        candidate = heappop(candidates)
        if candidate.positions == all_sheltered:
            return candidate.sent
        if fewest_sent[candidate.positions] < candidate.sent:
            continue
        sent = candidate.sent + 1
        for direction in DIRECTIONS:
            positions = after_broadcast(areas, candidate.positions, direction)
            if fewest_sent.get(positions, NEVER) <= sent:
                continue
            still_needed = max(table.left_from(positions) for table in tables)
            if still_needed != NEVER:
                fewest_sent[positions] = sent
                heappush(candidates, Candidate(sent + still_needed, sent, positions))
    raise ValueError("no broadcast shelters every robot at once")


def part1(text: str) -> int:
    return prod(fewest_instructions(region) for region in regions_in(text))


def part2(text: str) -> int:
    return prod(fewest_broadcast_instructions(region) for region in regions_in(text))


if __name__ == "__main__":
    text = puzzle_input(2026, 10)
    print(part1(text))
    print(part2(text))
