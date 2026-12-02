from aoc import data
from aoc.site import Puzzle


def test_an_example_given_inside_a_sentence_is_read_from_its_own_folder_in_the_cache(
    puzzle: Puzzle,
) -> None:
    (puzzle.examples_dir / "inline").mkdir(parents=True)
    (puzzle.examples_dir / "inline" / "02.txt").write_text("abc")

    assert data.inline_example(puzzle.year, puzzle.day, 2) == "abc"
