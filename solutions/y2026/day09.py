from dataclasses import dataclass
from typing import NamedTuple

import networkx
import z3

from aoc.data import puzzle_input

OBSTRUCTION = "#"
DAMAGED = "."
CONNECTIONS_PER_TRACE = 2
BASE_PRINT_TIME = {"|": 2, "-": 3, "F": 5, "7": 7, "L": 11, "J": 13}
FIRST_POSITION_FACTOR = 1
FACTOR_PER_TILE_FROM_TOP = 1
FACTOR_PER_TILE_FROM_LEFT = 1000


class Direction(NamedTuple):
    down: int
    right: int


UP = Direction(-1, 0)
DOWN = Direction(1, 0)
LEFT = Direction(0, -1)
RIGHT = Direction(0, 1)
DIRECTIONS = (UP, DOWN, LEFT, RIGHT)
CONNECTIONS = {
    "|": frozenset({UP, DOWN}),
    "-": frozenset({LEFT, RIGHT}),
    "F": frozenset({DOWN, RIGHT}),
    "7": frozenset({DOWN, LEFT}),
    "L": frozenset({UP, RIGHT}),
    "J": frozenset({UP, LEFT}),
}
SHAPE_CONNECTING = {directions: shape for shape, directions in CONNECTIONS.items()}


class Tile(NamedTuple):
    row: int
    column: int


class Link(NamedTuple):
    first: Tile
    second: Tile


@dataclass(frozen=True)
class Board:
    rows: tuple[str, ...]

    def shape_at(self, tile: Tile) -> str:
        on_board = 0 <= tile.row < len(self.rows) and 0 <= tile.column < len(self.rows[0])
        return self.rows[tile.row][tile.column] if on_board else OBSTRUCTION

    def traces(self) -> list[Tile]:
        return [
            Tile(row, column)
            for row, shapes in enumerate(self.rows)
            for column, shape in enumerate(shapes)
            if shape != OBSTRUCTION
        ]


def board_in(text: str) -> Board:
    return Board(tuple(text.strip().splitlines()))


def link_from(tile: Tile, direction: Direction) -> Link:
    neighbour = Tile(tile.row + direction.down, tile.column + direction.right)
    return Link(min(tile, neighbour), max(tile, neighbour))


def links_of(tile: Tile) -> list[Link]:
    return [link_from(tile, direction) for direction in DIRECTIONS]


def links_the_sketch_settles(board: Board) -> dict[Link, bool]:
    connected: dict[Link, bool] = {}
    for tile in board.traces():
        shape = board.shape_at(tile)
        for direction in DIRECTIONS:
            link = link_from(tile, direction)
            if OBSTRUCTION in (board.shape_at(link.first), board.shape_at(link.second)):
                connected[link] = False
            elif shape != DAMAGED:
                connected[link] = direction in CONNECTIONS[shape]
    return connected


def deduced_links(board: Board) -> dict[Link, bool]:
    connected = links_the_sketch_settles(board)
    tiles_to_look_at = board.traces()
    while tiles_to_look_at:
        links = links_of(tiles_to_look_at.pop())
        undecided = [link for link in links if link not in connected]
        connections = sum(connected.get(link, False) for link in links)
        if connections == CONNECTIONS_PER_TRACE:
            for link in undecided:
                connected[link] = False
                tiles_to_look_at += [link.first, link.second]
        elif connections + len(undecided) == CONNECTIONS_PER_TRACE:
            for link in undecided:
                connected[link] = True
                tiles_to_look_at += [link.first, link.second]
    return connected


def circuits_formed(connected: dict[Link, bool]) -> list[set[Tile]]:
    joined_tiles: networkx.Graph[Tile] = networkx.Graph()
    joined_tiles.add_edges_from(link for link, is_connected in connected.items() if is_connected)
    return list(networkx.connected_components(joined_tiles))


def single_circuit_links(board: Board) -> dict[Link, bool]:
    connected = deduced_links(board)
    traces = board.traces()
    undecided = {
        link: z3.Bool(str(link))
        for tile in traces
        for link in links_of(tile)
        if link not in connected
    }
    solver = z3.Solver()
    for tile in traces:
        links = links_of(tile)
        choices = [(undecided[link], 1) for link in links if link in undecided]
        connections = sum(connected.get(link, False) for link in links)
        if choices:
            solver.add(z3.PbEq(choices, CONNECTIONS_PER_TRACE - connections))
    while True:
        solver.check()
        model = solver.model()
        candidate = connected | {
            link: z3.is_true(model.eval(choice, model_completion=True))
            for link, choice in undecided.items()
        }
        circuits = circuits_formed(candidate)
        if len(circuits) == 1:
            return candidate
        # A circuit that leaves tiles out has to be opened, so one link out of it must be made.
        for circuit in circuits:
            ways_out = [
                choice
                for link, choice in undecided.items()
                if (link.first in circuit) != (link.second in circuit)
            ]
            solver.add(z3.Or(ways_out))


def shape_given(board: Board, tile: Tile, connected: dict[Link, bool]) -> str:
    shape = board.shape_at(tile)
    links = {direction: link_from(tile, direction) for direction in DIRECTIONS}
    if shape != DAMAGED or any(link not in connected for link in links.values()):
        return shape
    return SHAPE_CONNECTING[
        frozenset(direction for direction, link in links.items() if connected[link])
    ]


def repaired_with(board: Board, connected: dict[Link, bool]) -> Board:
    return Board(
        tuple(
            "".join(shape_given(board, Tile(row, column), connected) for column in range(len(line)))
            for row, line in enumerate(board.rows)
        )
    )


def partly_repaired(board: Board) -> Board:
    return repaired_with(board, deduced_links(board))


def fully_repaired(board: Board) -> Board:
    return repaired_with(board, single_circuit_links(board))


def position_factor(tile: Tile) -> int:
    from_top = FACTOR_PER_TILE_FROM_TOP * tile.row
    from_left = FACTOR_PER_TILE_FROM_LEFT * tile.column
    return FIRST_POSITION_FACTOR + from_top + from_left


def print_time(board: Board) -> int:
    return sum(
        BASE_PRINT_TIME.get(board.shape_at(tile), 0) * position_factor(tile)
        for tile in board.traces()
    )


def part1(text: str) -> int:
    return print_time(partly_repaired(board_in(text)))


def part2(text: str) -> int:
    return print_time(fully_repaired(board_in(text)))


if __name__ == "__main__":
    text = puzzle_input(2026, 9)
    print(part1(text))
    print(part2(text))
