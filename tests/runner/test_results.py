from datetime import timedelta

import pytest
from typer.testing import CliRunner

from aoc import cli, results, site
from aoc.site import Puzzle
from aoc.submit import Attempt, Ledger, Verdict

LAST_DAY = results.EVENT_DAYS[-1]


def sent(puzzle: Puzzle, part: int, verdict: Verdict, seconds_after_unlock: int) -> Attempt:
    at = puzzle.unlock + timedelta(seconds=seconds_after_unlock)
    return Attempt(part, "31337", at.isoformat(), verdict)


@pytest.fixture
def answers_sent(puzzle: Puzzle) -> None:
    first, last = Puzzle(results.EVENT_YEAR, 1), Puzzle(results.EVENT_YEAR, LAST_DAY)
    Ledger(
        [
            sent(first, 1, Verdict.WRONG, 30),
            sent(first, 1, Verdict.RIGHT, 95),
            sent(first, 2, Verdict.WRONG, 3725),
        ]
    ).save(first.ledger_path)
    Ledger([sent(last, 1, Verdict.RIGHT, 7)]).save(last.ledger_path)


@pytest.mark.parametrize(
    "row",
    [
        pytest.param("| 1 | 0:01:35 | 2 | not solved | 1 |", id="a star and a part left unsolved"),
        pytest.param(
            f"| {LAST_DAY} | 0:00:07 | 1 | no puzzle | 0 |",
            id="the last day, whose second star has no puzzle",
        ),
    ],
)
@pytest.mark.usefixtures("answers_sent")
def test_the_results_page_has_a_row_for(row: str) -> None:
    assert row in results.results_page().splitlines()


@pytest.mark.usefixtures("answers_sent")
def test_the_results_page_lists_only_the_days_with_an_answer_sent() -> None:
    assert results.days_listed(results.results_page()) == [1, LAST_DAY]


@pytest.mark.usefixtures("answers_sent")
def test_no_answer_is_shown_on_the_results_page() -> None:
    assert "31337" not in results.results_page()


@pytest.mark.usefixtures("answers_sent")
def test_the_results_command_writes_the_page(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr(results, "RESULTS", site.CACHE / "RESULTS.md")
    monkeypatch.setattr(cli, "ROOT", site.CACHE)

    CliRunner().invoke(cli.app, ["results"])

    assert (site.CACHE / "RESULTS.md").read_text() == results.results_page()
