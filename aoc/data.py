from aoc.site import Puzzle


def puzzle_input(year: int, day: int) -> str:
    return Puzzle(year, day).input_path.read_text()


def example(year: int, day: int, block: int) -> str:
    return (Puzzle(year, day).examples_dir / f"{block:02}.txt").read_text()


def inline_example(year: int, day: int, number: int) -> str:
    return (Puzzle(year, day).examples_dir / "inline" / f"{number:02}.txt").read_text()
