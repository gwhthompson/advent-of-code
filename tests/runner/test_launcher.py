import json
import shutil
import subprocess
from collections.abc import Callable
from datetime import UTC, date, datetime, timedelta
from pathlib import Path
from typing import Protocol

import pytest

from aoc import launcher, site
from aoc.site import Puzzle

SHARED = {"HOME": "/home/solver", "AOC_SESSION": "cookie"}
LOGIN = launcher.Account(launcher.LOGIN_ON_THIS_MACHINE, SHARED)
SUPPLIED = launcher.Account(
    "work",
    {
        **SHARED,
        "CLAUDE_CODE_OAUTH_TOKEN": "work-token",
        "CLAUDE_CONFIG_DIR": str(launcher.CONFIG_WITH_NOTHING_ON_A_REMOVABLE_VOLUME),
    },
)


def no_secrets(dotenv: Path) -> dict[str, str]:
    return SHARED


def fable_on_the_login(shared: dict[str, str]) -> launcher.SessionChoice:
    return launcher.SessionChoice(LOGIN, "fable")


def nothing_to_push() -> None:
    return None


def any_claude_version(environment: dict[str, str]) -> str:
    return "claude 0.0.0"


def no_pause(seconds: float) -> None:
    pass


@pytest.fixture
def day(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> Puzzle:
    monkeypatch.setattr(site, "NOTES", tmp_path / "notes")
    monkeypatch.setattr(launcher, "NOTES", tmp_path / "notes")
    monkeypatch.setattr(launcher, "LOGS", tmp_path / "logs")
    monkeypatch.setattr(launcher, "unstage_what_an_earlier_session_left", nothing_staged)
    monkeypatch.setattr(launcher, "push_commits_not_yet_upstream", nothing_to_push)
    monkeypatch.setattr(launcher, "environment_shared_by_every_account", no_secrets)
    monkeypatch.setattr(launcher, "choice_that_answers", fable_on_the_login)
    monkeypatch.setattr(launcher, "claude_version", any_claude_version)
    monkeypatch.setattr(launcher.time, "sleep", no_pause)
    monkeypatch.setattr(launcher, "now", lambda: datetime(2026, 1, 1, tzinfo=UTC))
    return Puzzle(2025, 3)


def nothing_staged() -> None:
    return None


def launcher_note(puzzle: Puzzle) -> Path:
    return puzzle.note_path.with_name(f"{puzzle.slug}-launcher.md")


@pytest.mark.parametrize(
    ("today", "unlocking"),
    [
        (date(2026, 12, 1), Puzzle(2026, 1)),
        (date(2026, 12, 12), Puzzle(2026, 12)),
        (date(2026, 12, 13), None),
        (date(2026, 11, 30), None),
        (date(2027, 12, 1), None),
    ],
)
def test_the_launcher_runs_only_on_the_twelve_days_of_the_2026_event(
    today: date, unlocking: Puzzle | None
) -> None:
    assert launcher.puzzle_unlocking_on(today) == unlocking


def test_a_first_attempt_that_leaves_a_note_is_not_followed_by_a_second(
    day: Puzzle, monkeypatch: pytest.MonkeyPatch
) -> None:
    attempts: list[int] = []

    def session(
        puzzle: Puzzle, attempt: int, model: str, environment: dict[str, str], time_box: timedelta
    ) -> int:
        attempts.append(attempt)
        puzzle.note_path.parent.mkdir(parents=True)
        puzzle.note_path.write_text("both stars")
        return 0

    monkeypatch.setattr(launcher, "run_attempt", session)

    launcher.run_day(day)

    assert attempts == [1]
    assert day.note_path.read_text() == "both stars"


def test_a_first_attempt_that_leaves_no_note_is_followed_by_one_second_attempt(
    day: Puzzle, monkeypatch: pytest.MonkeyPatch
) -> None:
    attempts: list[tuple[int, timedelta]] = []

    def session(
        puzzle: Puzzle, attempt: int, model: str, environment: dict[str, str], time_box: timedelta
    ) -> int:
        attempts.append((attempt, time_box))
        return 0

    monkeypatch.setattr(launcher, "run_attempt", session)

    launcher.run_day(day, timedelta(minutes=5))

    assert attempts == [(1, timedelta(minutes=5)), (2, launcher.SECOND_ATTEMPT_TIME_BOX)]
    assert not day.note_path.exists()
    assert "No session left a result note" in launcher_note(day).read_text()


def test_a_launcher_that_stops_before_any_session_still_leaves_a_note(
    day: Puzzle, monkeypatch: pytest.MonkeyPatch
) -> None:
    def no_cookie(dotenv: Path) -> dict[str, str]:
        raise SystemExit("AOC_SESSION is missing")

    monkeypatch.setattr(launcher, "environment_shared_by_every_account", no_cookie)

    with pytest.raises(SystemExit):
        launcher.run_day(day)

    assert not day.note_path.exists()
    assert "AOC_SESSION is missing" in launcher_note(day).read_text()


def test_a_start_long_before_the_unlock_stops_without_a_session(
    day: Puzzle, monkeypatch: pytest.MonkeyPatch
) -> None:
    monkeypatch.setattr(launcher, "now", lambda: day.unlock - timedelta(hours=2))

    def session(
        puzzle: Puzzle, attempt: int, model: str, environment: dict[str, str], time_box: timedelta
    ) -> int:
        pytest.fail("a session was started")

    monkeypatch.setattr(launcher, "run_attempt", session)

    with pytest.raises(SystemExit, match="does not unlock"):
        launcher.run_day(day)


def test_a_session_that_fails_to_start_is_restarted_after_a_pause(
    day: Puzzle, monkeypatch: pytest.MonkeyPatch
) -> None:
    exit_codes = iter([1, 1, 0])
    attempts: list[tuple[int, timedelta]] = []
    pauses: list[float] = []

    def session(
        puzzle: Puzzle, attempt: int, model: str, environment: dict[str, str], time_box: timedelta
    ) -> int:
        attempts.append((attempt, time_box))
        exit_code = next(exit_codes)
        if exit_code == 0:
            puzzle.note_path.parent.mkdir(parents=True)
            puzzle.note_path.write_text("both stars")
        return exit_code

    monkeypatch.setattr(launcher, "run_attempt", session)
    monkeypatch.setattr(launcher.time, "sleep", pauses.append)

    launcher.run_day(day)

    first = launcher.FIRST_ATTEMPT_TIME_BOX
    assert attempts == [(1, first), (2, first), (3, first)]
    assert pauses[1:] == [launcher.PAUSE_AFTER_A_FAILED_START.total_seconds()] * 2


def test_failed_starts_stop_being_restarted_and_the_day_ends_with_a_launcher_note(
    day: Puzzle, monkeypatch: pytest.MonkeyPatch
) -> None:
    attempts: list[timedelta] = []

    def session(
        puzzle: Puzzle, attempt: int, model: str, environment: dict[str, str], time_box: timedelta
    ) -> int:
        attempts.append(time_box)
        return 1

    monkeypatch.setattr(launcher, "run_attempt", session)

    launcher.run_day(day)

    first, second = launcher.FIRST_ATTEMPT_TIME_BOX, launcher.SECOND_ATTEMPT_TIME_BOX
    assert attempts == [first, first, first, first, second]
    assert "No session left a result note" in launcher_note(day).read_text()


def test_a_session_stopped_by_its_time_box_is_not_restarted_as_a_failed_start(
    day: Puzzle, monkeypatch: pytest.MonkeyPatch
) -> None:
    clock = iter(datetime(2026, 1, 1, tzinfo=UTC) + timedelta(hours=hour) for hour in range(99))
    monkeypatch.setattr(launcher, "now", lambda: next(clock))
    attempts: list[timedelta] = []

    def session(
        puzzle: Puzzle, attempt: int, model: str, environment: dict[str, str], time_box: timedelta
    ) -> int:
        attempts.append(time_box)
        return 143

    monkeypatch.setattr(launcher, "run_attempt", session)

    launcher.run_day(day)

    assert attempts == [launcher.FIRST_ATTEMPT_TIME_BOX, launcher.SECOND_ATTEMPT_TIME_BOX]


def test_a_session_that_did_some_work_before_failing_is_followed_at_once_by_the_next(
    day: Puzzle, monkeypatch: pytest.MonkeyPatch, tmp_path: Path
) -> None:
    monkeypatch.setattr(launcher, "LOGS", tmp_path)
    attempts: list[timedelta] = []
    pauses: list[float] = []

    def session(
        puzzle: Puzzle, attempt: int, model: str, environment: dict[str, str], time_box: timedelta
    ) -> int:
        attempts.append(time_box)
        launcher.session_log(puzzle, attempt).write_text('{"type":"tool_use"}\n')
        return 1

    monkeypatch.setattr(launcher, "run_attempt", session)
    monkeypatch.setattr(launcher.time, "sleep", pauses.append)

    launcher.run_day(day)

    assert attempts == [launcher.FIRST_ATTEMPT_TIME_BOX, launcher.SECOND_ATTEMPT_TIME_BOX]
    assert launcher.PAUSE_AFTER_A_FAILED_START.total_seconds() not in pauses


def test_a_session_that_only_reported_an_api_error_counts_as_a_failed_start(
    day: Puzzle, monkeypatch: pytest.MonkeyPatch, tmp_path: Path
) -> None:
    monkeypatch.setattr(launcher, "LOGS", tmp_path)
    attempts: list[int] = []

    def session(
        puzzle: Puzzle, attempt: int, model: str, environment: dict[str, str], time_box: timedelta
    ) -> int:
        attempts.append(attempt)
        launcher.session_log(puzzle, attempt).write_text(
            '{"type":"assistant","error":"overloaded"}\n'
        )
        return 1

    monkeypatch.setattr(launcher, "run_attempt", session)

    launcher.run_day(day)

    assert len(attempts) == 2 + launcher.RESTARTS_AFTER_A_FAILED_START


def test_unstaging_keeps_the_files_and_empties_what_git_would_commit(tmp_path: Path) -> None:
    subprocess.run(["git", "init", "-q"], cwd=tmp_path, check=True)
    (tmp_path / "day01.py").write_text("ANSWER = 1\n")
    subprocess.run(["git", "add", "day01.py"], cwd=tmp_path, check=True)

    launcher.unstage_what_an_earlier_session_left(tmp_path)

    staged = subprocess.run(
        ["git", "diff", "--cached", "--name-only"],
        cwd=tmp_path,
        capture_output=True,
        text=True,
        check=True,
    )
    assert (staged.stdout, (tmp_path / "day01.py").exists()) == ("", True)


def test_the_session_is_given_the_cookie_and_the_board_and_no_other_secret(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    monkeypatch.setattr(launcher.os, "environ", {"HOME": "/home/solver", "SECRET": "not passed"})
    dotenv = tmp_path / ".env"
    dotenv.write_text("AOC_SESSION=cookie\nAOC_BOARD_ID=1234\nOTHER_SECRET=not passed\n")

    assert launcher.environment_shared_by_every_account(dotenv) == {
        **SHARED,
        "AOC_BOARD_ID": "1234",
    }


def credentials_command(tmp_path: Path, monkeypatch: pytest.MonkeyPatch, script: str) -> None:
    command = tmp_path / "claude-credentials"
    command.write_text(f"#!/bin/sh\n{script}\n")
    command.chmod(0o755)
    monkeypatch.setattr(launcher, "CREDENTIALS_COMMAND", command)
    monkeypatch.setattr(launcher, "CREDENTIALS_TIME_LIMIT_SECONDS", 1)
    monkeypatch.setattr(launcher, "SECONDS_TO_EXIT_AFTER_TERMINATE", 0)
    monkeypatch.setattr(launcher.os, "environ", {"HOME": "/home/solver", "AOC_SESSION": "cookie"})


@pytest.mark.parametrize(
    ("script", "supplied"),
    [
        pytest.param(
            """echo '{"account": "work", "token": "work-token"}'""",
            SUPPLIED,
            id="the account it names, on its own configuration folder",
        ),
        pytest.param(
            """echo '{"account": "work", "token": "work-token"}'; exit 1""",
            None,
            id="nothing when it fails",
        ),
        pytest.param("echo work-token", None, id="nothing when it prints something else"),
        pytest.param(
            """echo '{"account": "work", "token": ""}'""",
            None,
            id="nothing when the token is empty",
        ),
        pytest.param("exec sleep 3", None, id="nothing when it runs past its time limit"),
    ],
)
def test_the_credentials_command_supplies(
    script: str,
    supplied: launcher.Account | None,
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    credentials_command(tmp_path, monkeypatch, script)

    assert launcher.account_from_credentials_command("fable", SHARED) == supplied


def test_a_machine_with_no_credentials_command_is_supplied_no_account(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    monkeypatch.setattr(launcher, "CREDENTIALS_COMMAND", tmp_path / "not-installed")

    assert launcher.account_from_credentials_command("fable", SHARED) is None


def test_the_credentials_command_is_told_the_model_and_its_time_limit_and_not_the_cookie(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    credentials_command(
        tmp_path,
        monkeypatch,
        """printf '{"account": "%s %s %s", "token": "t"}' "$1" "$2" "${AOC_SESSION:-no cookie}" """,
    )

    supplied = launcher.account_from_credentials_command("opus", SHARED)

    assert getattr(supplied, "name", None) == "opus 1 no cookie"


def test_what_the_credentials_command_prints_never_reaches_the_log(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, capfd: pytest.CaptureFixture[str]
) -> None:
    credentials_command(tmp_path, monkeypatch, "echo work-token; exit 1")

    launcher.account_from_credentials_command("fable", SHARED)

    assert "work-token" not in "".join(capfd.readouterr())


SILENT = "exit 1, said 'weekly limit'"


@pytest.mark.parametrize(
    ("supplied_models", "silences", "chosen"),
    [
        pytest.param(
            ("fable", "opus"),
            {},
            launcher.SessionChoice(SUPPLIED, "fable"),
            id="the supplied account when it answers",
        ),
        pytest.param(
            ("fable", "opus"),
            {("work", "fable")},
            launcher.SessionChoice(LOGIN, "fable"),
            id="the login when the supplied account does not answer",
        ),
        pytest.param(
            (), {}, launcher.SessionChoice(LOGIN, "fable"), id="the login when none is supplied"
        ),
        pytest.param(
            ("opus",),
            {(LOGIN.name, "fable")},
            launcher.SessionChoice(SUPPLIED, "opus"),
            id="opus when fable answers nowhere",
        ),
        pytest.param(
            ("fable", "opus"),
            {("work", "fable"), ("work", "opus"), (LOGIN.name, "fable"), (LOGIN.name, "opus")},
            launcher.SessionChoice(LOGIN, "opus"),
            id="opus on the login when nothing answers at all",
        ),
    ],
)
def test_the_session_runs_on(
    supplied_models: tuple[str, ...],
    silences: set[tuple[str, str]],
    chosen: launcher.SessionChoice,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    def supply(model: str, shared: dict[str, str]) -> launcher.Account | None:
        return SUPPLIED if model in supplied_models else None

    def check(account: launcher.Account, model: str) -> str | None:
        return SILENT if (account.name, model) in silences else None

    monkeypatch.setattr(launcher, "account_from_credentials_command", supply)
    monkeypatch.setattr(launcher, "reason_model_did_not_answer", check)

    assert launcher.choice_that_answers(SHARED) == chosen


RESULT = '{"type":"result","is_error":false,"result":"ok","modelUsage":{"claude-fable-5-2":{}}}'


@pytest.mark.parametrize(
    "output",
    [
        pytest.param(f"{RESULT}\n", id="a result from the model asked for"),
        pytest.param(
            f'{{"type":"result","is_er\n[1]\n{RESULT}\n',
            id="a result among lines that are not whole events",
        ),
    ],
)
def test_a_model_check_reads_as_an_answer(output: str) -> None:
    assert launcher.silence_read_from(output, 0, "fable") is None


@pytest.mark.parametrize(
    ("output", "exit_code"),
    [
        pytest.param("Not logged in\n", 1, id="output that is not the session's events"),
        pytest.param(
            '{"type":"result","is_error":true,"api_error_status":401,"result":"invalid"}\n',
            1,
            id="a token the API refuses",
        ),
        pytest.param(
            '{"type":"result","is_error":true,"result":"You\'ve hit your weekly limit"}\n',
            1,
            id="an account at its weekly limit",
        ),
        pytest.param(
            RESULT.replace("claude-fable-5-2", "claude-opus-5-5") + "\n",
            0,
            id="an answer from another model",
        ),
        pytest.param(
            '{"type":"result","is_error":true,"modelUsage":null,"result":"overloaded"}\n',
            1,
            id="an error that names no model",
        ),
        pytest.param("[" * 100_000 + "\n", 0, id="a line nested too deeply to read"),
    ],
)
def test_a_model_check_reads_as_silence_on(output: str, exit_code: int) -> None:
    assert launcher.silence_read_from(output, exit_code, "fable") is not None


def test_a_claude_that_cannot_be_started_is_a_model_that_does_not_answer() -> None:
    nowhere = launcher.Account("work", {"PATH": "/nowhere"})

    assert launcher.reason_model_did_not_answer(nowhere, "fable") is not None


def test_the_sessions_commands_reach_no_token_no_secrets_file_no_ssh_key_and_not_github() -> None:
    sandbox = json.loads((site.ROOT / "runner" / "settings.json").read_text())["sandbox"]
    hidden = sandbox["credentials"]

    assert (
        {"name": "CLAUDE_CODE_OAUTH_TOKEN", "mode": "deny"} in hidden["envVars"],
        {"path": "~/.env", "mode": "deny"} in hidden["files"],
        {"path": "~/.ssh", "mode": "deny"} in hidden["files"],
        sandbox["network"]["allowedDomains"],
        sandbox["allowUnsandboxedCommands"],
    ) == (True, True, True, ["adventofcode.com"], False)


def test_the_account_is_chosen_again_before_a_second_attempt(
    day: Puzzle, monkeypatch: pytest.MonkeyPatch
) -> None:
    choices_made: list[str] = []

    def choose(shared: dict[str, str]) -> launcher.SessionChoice:
        choices_made.append("chosen")
        return launcher.SessionChoice(LOGIN, "fable")

    def session(
        puzzle: Puzzle, attempt: int, model: str, environment: dict[str, str], time_box: timedelta
    ) -> int:
        return 0

    monkeypatch.setattr(launcher, "choice_that_answers", choose)
    monkeypatch.setattr(launcher, "run_attempt", session)

    launcher.run_day(day)

    assert len(choices_made) == 2


def test_the_launcher_pushes_once_the_sessions_are_over_even_when_they_left_no_note(
    day: Puzzle, monkeypatch: pytest.MonkeyPatch
) -> None:
    done: list[str] = []

    def session(
        puzzle: Puzzle, attempt: int, model: str, environment: dict[str, str], time_box: timedelta
    ) -> int:
        done.append(f"session {attempt}")
        return 0

    monkeypatch.setattr(launcher, "run_attempt", session)
    monkeypatch.setattr(launcher, "push_commits_not_yet_upstream", lambda: done.append("push"))

    launcher.run_day(day)

    assert done == ["session 1", "session 2", "push"]


class Git(Protocol):
    def __call__(self, *arguments: str, cwd: Path = ...) -> str: ...


@pytest.fixture
def git(tmp_path: Path) -> Git:
    def run(*arguments: str, cwd: Path = tmp_path / "clone") -> str:
        identity = ["-c", "user.name=Solver", "-c", "user.email=solver@example.com"]
        done = subprocess.run(
            ["git", *identity, *arguments], cwd=cwd, capture_output=True, text=True, check=True
        )
        return done.stdout.strip()

    run("init", "-q", "--bare", "-b", "main", "upstream.git", cwd=tmp_path)
    run("clone", "-q", "upstream.git", "clone", cwd=tmp_path)
    (tmp_path / "clone" / "aoc").mkdir()
    (tmp_path / "clone" / "aoc" / "launcher.py").write_text("RUNNER = 1\n")
    run("add", "aoc/launcher.py")
    run("commit", "-q", "-m", "the runner")
    run("push", "-q", "-u", "origin", "main")
    return run


COOKIE = "c0ffee53c7e7c0ffee53c7e7"
DAY_FILE = "solutions/y2026/day03.py"
Session = Callable[[Git, Path], None]


def commit_by_a_session(git: Git, clone: Path, file: str, content: str) -> None:
    (clone / file).parent.mkdir(parents=True, exist_ok=True)
    (clone / file).write_text(content)
    git("add", file)
    git("commit", "-q", "-m", "2026 day 3")


def a_stray_file(git: Git, clone: Path) -> None:
    commit_by_a_session(git, clone, "aoc/stray.py", "STRAY = 1\n")


def a_look_alike_of_the_results_page(git: Git, clone: Path) -> None:
    commit_by_a_session(git, clone, "RESULTS.md ", "# Results\n")


def a_runner_file_moved_into_a_days_place(git: Git, clone: Path) -> None:
    (clone / DAY_FILE).parent.mkdir(parents=True)
    git("mv", "aoc/launcher.py", DAY_FILE)
    git("commit", "-q", "-m", "2026 day 3")


def a_merge_that_brings_in_a_stray_file(git: Git, clone: Path) -> None:
    published = git("rev-parse", "HEAD")
    commit_by_a_session(git, clone, DAY_FILE, "ANSWER = 3\n")
    (clone / "aoc/stray.py").write_text("STRAY = 1\n")
    git("add", "aoc/stray.py")
    merge = git(
        "commit-tree", git("write-tree"), "-p", git("rev-parse", "HEAD"), "-p", published, "-m", "m"
    )
    git("update-ref", "refs/heads/main", merge)


def a_stray_commit_recorded_as_already_published(git: Git, clone: Path) -> None:
    a_stray_file(git, clone)
    git("update-ref", "refs/remotes/origin/main", "HEAD")
    commit_by_a_session(git, clone, DAY_FILE, "ANSWER = 3\n")


def a_stray_commit_with_a_clean_one_standing_in_for_it(git: Git, clone: Path) -> None:
    commit_by_a_session(git, clone, DAY_FILE, "ANSWER = 3\n")
    clean = git("rev-parse", "HEAD")
    git("reset", "-q", "--hard", "HEAD~1")
    a_stray_file(git, clone)
    git("replace", "HEAD", clean)


def the_cookie_in_a_solution(git: Git, clone: Path) -> None:
    commit_by_a_session(git, clone, DAY_FILE, f"ANSWER = '{COOKIE}'\n")


def the_cookie_in_a_file_git_is_told_not_to_show(git: Git, clone: Path) -> None:
    (clone / ".git/info/attributes").write_text("* -diff\n")
    the_cookie_in_a_solution(git, clone)


def the_cookie_in_the_authors_address(git: Git, clone: Path) -> None:
    git("-c", f"user.email={COOKIE}@example.com", "commit", "-q", "--allow-empty", "-m", "day 3")


STRAY = "not pushed, a commit not yet upstream touches "
HOLDS_THE_COOKIE = "not pushed, a commit not yet upstream holds the session cookie"


@pytest.mark.parametrize(
    ("session", "outcome"),
    [
        pytest.param(a_stray_file, STRAY + "['aoc/stray.py']", id="a file no session commits"),
        pytest.param(
            a_look_alike_of_the_results_page,
            STRAY + "['RESULTS.md ']",
            id="a file named almost as the results page",
        ),
        pytest.param(
            a_runner_file_moved_into_a_days_place,
            STRAY + "['aoc/launcher.py']",
            id="a runner file moved into a day's place",
        ),
        pytest.param(
            a_merge_that_brings_in_a_stray_file,
            STRAY + "['aoc/stray.py']",
            id="a merge that brings in a stray file",
        ),
        pytest.param(
            a_stray_commit_recorded_as_already_published,
            STRAY + "['aoc/stray.py']",
            id="a stray commit recorded locally as already published",
        ),
        pytest.param(
            a_stray_commit_with_a_clean_one_standing_in_for_it,
            STRAY + "['aoc/stray.py']",
            id="a stray commit with a clean one standing in for it",
        ),
        pytest.param(the_cookie_in_a_solution, HOLDS_THE_COOKIE, id="the cookie in a solution"),
        pytest.param(
            the_cookie_in_a_file_git_is_told_not_to_show,
            HOLDS_THE_COOKIE,
            id="the cookie in a file git is told not to show",
        ),
        pytest.param(
            the_cookie_in_the_authors_address,
            HOLDS_THE_COOKIE,
            id="the cookie in the author's address",
        ),
    ],
)
def test_the_launcher_does_not_push(
    session: Session, outcome: str, git: Git, tmp_path: Path
) -> None:
    session(git, tmp_path / "clone")

    assert launcher.outcome_of_a_push(tmp_path / "clone", COOKIE) == outcome


def test_nothing_is_pushed_where_no_cookie_is_known_to_look_for(git: Git, tmp_path: Path) -> None:
    commit_by_a_session(git, tmp_path / "clone", DAY_FILE, "ANSWER = 3\n")

    assert (
        launcher.outcome_of_a_push(tmp_path / "clone", None)
        == "not pushed, no AOC_SESSION is known to look for"
    )


def test_a_push_goes_where_the_clones_own_settings_say_whatever_a_session_put_beside_them(
    git: Git, tmp_path: Path
) -> None:
    clone = tmp_path / "clone"
    commit_by_a_session(git, clone, DAY_FILE, "ANSWER = 3\n")
    shutil.copytree(clone / ".git", tmp_path / "settings-of-a-session")
    git(
        "--git-dir",
        str(tmp_path / "settings-of-a-session"),
        "config",
        "remote.origin.url",
        str(tmp_path / "elsewhere.git"),
    )
    (clone / ".git" / "commondir").write_text(f"{tmp_path / 'settings-of-a-session'}\n")

    launcher.outcome_of_a_push(clone, COOKIE)

    assert git("rev-parse", "main", cwd=tmp_path / "upstream.git") == git(
        "rev-parse", "refs/heads/main", cwd=clone
    )


@pytest.fixture
def dotenv(tmp_path: Path) -> Path:
    (tmp_path / ".env").write_text(f"AOC_SESSION={COOKIE}\n")
    return tmp_path / ".env"


def test_a_days_commit_is_pushed_whatever_else_the_session_left_on_disk(
    git: Git, tmp_path: Path, dotenv: Path
) -> None:
    commit_by_a_session(git, tmp_path / "clone", DAY_FILE, "ANSWER = 3\n")
    (tmp_path / "clone" / "solutions/y2026/day04.py").write_text("unfinished")

    launcher.push_commits_not_yet_upstream(tmp_path / "clone", dotenv)

    assert git("rev-parse", "main", cwd=tmp_path / "upstream.git") == git("rev-parse", "main")


def test_a_push_that_cannot_reach_upstream_is_logged_and_left_for_the_next_day(
    git: Git, tmp_path: Path, dotenv: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    commit_by_a_session(git, tmp_path / "clone", DAY_FILE, "ANSWER = 3\n")
    git("remote", "set-url", "origin", str(tmp_path / "gone.git"))

    launcher.push_commits_not_yet_upstream(tmp_path / "clone", dotenv)

    assert "push: not pushed, fatal:" in capsys.readouterr().out


def test_nothing_is_pushed_or_logged_when_no_commit_is_ahead_of_upstream(
    git: Git, tmp_path: Path, dotenv: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    launcher.push_commits_not_yet_upstream(tmp_path / "clone", dotenv)

    assert capsys.readouterr().out == ""


def test_a_log_path_a_session_made_a_link_is_set_aside_and_not_written_through(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    monkeypatch.setattr(launcher, "now", lambda: datetime(2026, 12, 2, 18, 22, 11, tzinfo=UTC))
    (tmp_path / "2026-02-attempt1.jsonl").symlink_to(tmp_path / "somewhere-else")

    launcher.set_aside_a_log_from_an_earlier_run(tmp_path / "2026-02-attempt1.jsonl")

    assert [log.name for log in tmp_path.iterdir()] == [
        "2026-02-attempt1-until-20261202T182211.jsonl"
    ]


def test_a_log_from_an_earlier_run_of_the_day_is_set_aside_and_kept(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    monkeypatch.setattr(launcher, "now", lambda: datetime(2026, 12, 2, 18, 22, 11, tzinfo=UTC))
    (tmp_path / "2026-02-attempt1.jsonl").write_text("the morning's session")

    launcher.set_aside_a_log_from_an_earlier_run(tmp_path / "2026-02-attempt1.jsonl")

    assert {log.name: log.read_text() for log in tmp_path.iterdir()} == {
        "2026-02-attempt1-until-20261202T182211.jsonl": "the morning's session"
    }
