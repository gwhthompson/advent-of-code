import json
from collections.abc import Generator
from contextlib import contextmanager
from datetime import date, timedelta
from typing import Annotated

import httpx
import typer

from aoc import board, check, fetch, launcher, results, submit
from aoc.site import ROOT, Puzzle, SiteError, open_site
from aoc.submit import Candidate

app = typer.Typer(no_args_is_help=True, add_completion=False, pretty_exceptions_enable=False)

EXIT_CODES = {
    submit.Outcome.RIGHT: 0,
    submit.Outcome.WRONG: 1,
    submit.Outcome.REFUSED: 2,
    submit.Outcome.SITE_PROBLEM: 3,
}


@contextmanager
def site_or_exit() -> Generator[httpx.Client]:
    try:
        with open_site() as http:
            yield http
    except (SiteError, httpx.HTTPError) as problem:
        typer.echo(f"SITE PROBLEM: {problem}", err=True)
        raise typer.Exit(EXIT_CODES[submit.Outcome.SITE_PROBLEM]) from problem


@app.command("fetch")
def fetch_puzzle(year: int, day: int) -> None:
    """Download the day's puzzle page, and its input once."""
    puzzle = Puzzle(year, day)
    with site_or_exit() as http:
        fetched = fetch.fetch(puzzle, http)
    typer.echo(f"puzzle: {puzzle.puzzle_path.relative_to(ROOT)}")
    typer.echo(f"parts visible: {fetched.parts_visible}")
    typer.echo(f"accepted answers so far: {fetched.accepted_answers or 'none'}")
    typer.echo(
        f"example blocks: {fetched.example_count} in {puzzle.examples_dir.relative_to(ROOT)}/"
    )
    typer.echo(f"input: {puzzle.input_path.relative_to(ROOT)} ({fetched.input_line_count} lines)")


@app.command("submit", context_settings={"ignore_unknown_options": True})
def submit_answer(year: int, day: int, part: int, answer: str) -> None:
    """Post one answer, once the part's worked examples pass."""
    with site_or_exit() as http:
        submission = submit.submit(
            Candidate(Puzzle(year, day), part, answer), http, submit.worked_examples_gate
        )
    typer.echo(f"{submission.outcome.upper()}: {submission.message}")
    raise typer.Exit(EXIT_CODES[submission.outcome])


@app.command("board")
def show_board(year: int, day: int) -> None:
    """Show when each board member got the day's stars."""
    with site_or_exit() as http:
        members = board.read_board(Puzzle(year, day), http)
    for member in sorted(members, key=lambda member: -member.local_score):
        stars = ", ".join(
            f"part {part} at {delay} after unlock"
            for part, delay in sorted(member.star_delays.items())
        )
        typer.echo(
            f"member {json.dumps(member.name)} (score {member.local_score}): "
            f"{stars or 'no star this day'}"
        )


@app.command("check")
def check_daily_work() -> None:
    """Check the solutions and their tests: format, lint, types, comments and tests."""
    failed = check.failed_steps()
    for step in failed:
        typer.echo(f"--- {step.name}\n{step.findings}\n")
    if failed:
        typer.echo(
            f"CHECK FAILED: {', '.join(step.name for step in failed)}. Fix every finding, "
            "confirm the solution still prints the accepted answers, and run it again."
        )
        raise typer.Exit(1)
    typer.echo("CHECK PASSED")


@app.command("results")
def write_results() -> None:
    """Rebuild RESULTS.md for the event year from the answers sent."""
    results.RESULTS.write_text(results.results_page())
    typer.echo(f"written: {results.RESULTS.relative_to(ROOT)}")


@app.command("run-day")
def run_day(
    year: Annotated[int | None, typer.Argument()] = None,
    day: Annotated[int | None, typer.Argument()] = None,
    first_time_box_minutes: Annotated[int | None, typer.Option()] = None,
) -> None:
    """Solve the puzzle unlocking today, or a named past day as a rehearsal."""
    puzzle = (
        Puzzle(year, day)
        if year is not None and day is not None
        else launcher.puzzle_unlocking_on(date.today())
    )
    if puzzle is None:
        typer.echo("No Advent of Code 2026 puzzle unlocks today.")
        raise typer.Exit(0)
    if first_time_box_minutes is None:
        launcher.run_day(puzzle)
    else:
        launcher.run_day(puzzle, timedelta(minutes=first_time_box_minutes))
