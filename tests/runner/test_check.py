import subprocess
from pathlib import Path

import pytest
from typer.testing import CliRunner

from aoc import check, cli, results
from aoc.site import Puzzle
from aoc.submit import Attempt, Ledger, Verdict


def solution(tmp_path: Path, source: str) -> list[Path]:
    file = tmp_path / "day01.py"
    file.write_text(source)
    return [file]


def test_code_that_speaks_through_names_and_types_has_no_findings(tmp_path: Path) -> None:
    files = solution(tmp_path, "def part1(text: str) -> int:\n    return len(text)  # trap\n")

    assert check.prose_findings(files) == []


def test_a_docstring_is_a_finding(tmp_path: Path) -> None:
    files = solution(tmp_path, 'def part1(text: str) -> int:\n    """Count."""\n    return 1\n')

    assert "docstring" in check.prose_findings(files)[0]


def test_more_comment_lines_than_a_file_may_keep_is_a_finding(tmp_path: Path) -> None:
    files = solution(tmp_path, "# one\n# two\n# three\nANSWER = 1\n")

    assert "3 comment lines (lines 1, 2, 3)" in check.prose_findings(files)[0]


def test_a_hash_inside_a_string_is_not_a_comment(tmp_path: Path) -> None:
    files = solution(tmp_path, 'WALLS = "#" * 9\nOPEN = "#."\nGRID = "##"\n')

    assert check.prose_findings(files) == []


def test_the_command_names_each_failed_step_and_exits_1(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr(
        check, "failed_steps", lambda: [check.FailedStep("types", "day01.py:3 bad return")]
    )

    result = CliRunner().invoke(cli.app, ["check"])

    assert result.exit_code == 1
    assert "day01.py:3 bad return" in result.output
    assert "CHECK FAILED: types" in result.output


def test_the_command_passes_when_no_step_fails(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr(check, "failed_steps", list)

    result = CliRunner().invoke(cli.app, ["check"])

    assert result.exit_code == 0
    assert "CHECK PASSED" in result.output


def test_only_a_days_solution_and_tests_belong_beside_the_daily_work(tmp_path: Path) -> None:
    daily = [
        Path("solutions/y2026/day01.py"),
        Path("solutions/y2026/__init__.py"),
        Path("solutions/y2026/ruff.toml"),
        Path("tests/y2026/helpers.py"),
    ]

    strays = check.stray_files(daily, tmp_path)

    assert [stray.split(":")[0] for stray in strays] == [
        "solutions/y2026/__init__.py",
        "solutions/y2026/ruff.toml",
        "tests/y2026/helpers.py",
    ]


def test_a_conftest_that_pytest_would_load_is_a_finding_even_when_git_does_not_track_it(
    tmp_path: Path,
) -> None:
    (tmp_path / "tests" / "y2026").mkdir(parents=True)
    (tmp_path / "tests" / "y2026" / "conftest.py").write_text("")

    strays = check.stray_files([], tmp_path)

    assert strays[0].startswith("tests/y2026/conftest.py: pytest would load this")


def test_a_file_that_is_not_python_is_a_finding_and_not_a_crash(tmp_path: Path) -> None:
    files = solution(tmp_path, "def part1(:\n")

    assert "cannot be read as Python" in check.prose_findings(files, tmp_path)[0]


@pytest.mark.parametrize(
    ("file", "daily"),
    [
        pytest.param("solutions/y2026/day01.py", True, id="a solution"),
        pytest.param("tests/y2026/test_day01.py", True, id="a day's tests"),
        pytest.param("tests/__init__.py", False, id="the tests package"),
        pytest.param("tests/runner/test_check.py", False, id="a runner test"),
        pytest.param("aoc/check.py", False, id="the runner"),
    ],
)
def test_daily_work_is_the_solutions_and_every_test_outside_the_runners(
    file: str, daily: bool
) -> None:
    assert check.is_daily_work(Path(file)) is daily


@pytest.mark.parametrize(
    ("printed", "findings"),
    [
        pytest.param(["11", "31"], [], id="both accepted answers"),
        pytest.param(
            ["11", "32"],
            ["solutions/y2026/day01.py: prints 32 for part 2, and the site accepted 31."],
            id="a second answer the tidy-up changed",
        ),
        pytest.param(
            ["11"],
            ["solutions/y2026/day01.py: prints nothing for part 2, and the site accepted 31."],
            id="a second answer no longer printed",
        ),
    ],
)
def test_a_solution_run_on_the_real_input_gives(printed: list[str], findings: list[str]) -> None:
    day_file = Path("solutions/y2026/day01.py")

    assert check.answers_that_differ(day_file, {1: "11", 2: "31"}, printed) == findings


def test_a_last_day_with_one_accepted_answer_is_held_to_that_answer_alone() -> None:
    day_file = Path("solutions/y2026/day12.py")

    assert check.answers_that_differ(day_file, {1: "11"}, ["11"]) == []


def test_a_committed_day_is_run_and_held_to_the_answers_the_site_accepted(
    puzzle: Puzzle, tmp_path: Path
) -> None:
    Ledger([Attempt(1, "11", "", Verdict.RIGHT), Attempt(2, "30", "", Verdict.WRONG)]).save(
        puzzle.ledger_path
    )
    day_file = Path(f"solutions/y{puzzle.year}/day{puzzle.day:02}.py")
    (tmp_path / day_file).parent.mkdir(parents=True)
    (tmp_path / day_file).write_text("print(12)\nprint(30)\n")

    assert check.answers_the_site_did_not_accept([day_file], tmp_path) == [
        f"{day_file}: prints 12 for part 1, and the site accepted 11."
    ]


@pytest.fixture
def staged_results(puzzle: Puzzle, tmp_path: Path) -> Puzzle:
    first_day = Puzzle(results.EVENT_YEAR, 1)
    Ledger([Attempt(1, "11", first_day.unlock.isoformat(), Verdict.RIGHT)]).save(
        first_day.ledger_path
    )
    (tmp_path / "RESULTS.md").write_text(results.results_page())
    subprocess.run(["git", "init", "-q"], cwd=tmp_path, check=True)
    subprocess.run(["git", "add", "RESULTS.md"], cwd=tmp_path, check=True)
    return first_day


def test_a_results_page_built_from_the_answers_sent_has_no_finding(
    staged_results: Puzzle, tmp_path: Path
) -> None:
    assert check.stale_results(tmp_path) == []


def test_a_results_page_staged_before_the_latest_answer_is_a_finding(
    staged_results: Puzzle, tmp_path: Path
) -> None:
    Ledger(
        [Attempt(1, "11", "", Verdict.WRONG), *Ledger.load(staged_results.ledger_path).attempts]
    ).save(staged_results.ledger_path)

    assert check.stale_results(tmp_path) == [
        "RESULTS.md: not what the answers sent give. Run scripts/results, then git add RESULTS.md."
    ]


def test_a_results_page_is_not_judged_where_a_listed_days_answers_are_not_on_disk(
    staged_results: Puzzle, tmp_path: Path
) -> None:
    staged_results.ledger_path.unlink()

    assert check.stale_results(tmp_path) == []
