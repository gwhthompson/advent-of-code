import json
import os
import re
import signal
import subprocess
import sys
import time
from dataclasses import dataclass
from datetime import date, timedelta
from pathlib import Path
from typing import Any

from dotenv import dotenv_values

from aoc.site import LOGS, NOTES, ROOT, Puzzle, now

EVENT_YEAR = 2026
EVENT_MONTH = 12
EVENT_DAYS = range(1, 13)
FIRST_ATTEMPT_TIME_BOX = timedelta(minutes=60)
SECOND_ATTEMPT_TIME_BOX = timedelta(minutes=120)
LONGEST_WAIT_FOR_UNLOCK = timedelta(minutes=30)
SECONDS_TO_EXIT_AFTER_TERMINATE = 10
MODEL_CHECK_TIME_LIMIT_SECONDS = 60
MODELS_IN_ORDER = ("fable", "opus")
LOGIN_ON_THIS_MACHINE = "the login on this machine"
CREDENTIALS_COMMAND = Path.home() / ".config/advent-of-code/claude-credentials"
CREDENTIALS_TIME_LIMIT_SECONDS = 150
MOST_A_SESSION_MAY_SPEND_USD = 25
GIT_TIME_LIMIT_SECONDS = 300
ENDS_OF_WHAT_A_PUSH_SENDS = ("refs/remotes/origin/main^{commit}", "refs/heads/main^{commit}")
NAMES_OF_EVERY_FILE_TOUCHED = ("-m", "--no-renames", "--format=", "--name-only", "-z")
READING_ONLY_WHAT_A_PUSH_SENDS = (
    "--no-replace-objects",
    "-c",
    "core.commitGraph=false",
    "-c",
    "pack.useBitmaps=false",
)
FILE_A_SESSION_COMMITS = re.compile(
    r"solutions/y\d{4}/day\d\d\.py|tests/y\d{4}/test_day\d\d\.py|RESULTS\.md", re.ASCII
)
DOTENV = Path.home() / ".env"
CONFIG_WITH_NOTHING_ON_A_REMOVABLE_VOLUME = Path.home() / ".advent-of-code-runner"
FAILED_START = timedelta(minutes=2)
PAUSE_AFTER_A_FAILED_START = timedelta(minutes=5)
RESTARTS_AFTER_A_FAILED_START = 3
INHERITED_VARIABLES = ("HOME", "USER", "LOGNAME", "TMPDIR", "PATH")
RUN_APART_FROM_ATTENDED_SETUP = (
    "--settings",
    str(ROOT / "runner" / "settings.json"),
    "--setting-sources",
    "project",
    "--strict-mcp-config",
    "--no-session-persistence",
)


def puzzle_unlocking_on(today: date) -> Puzzle | None:
    if today.year == EVENT_YEAR and today.month == EVENT_MONTH and today.day in EVENT_DAYS:
        return Puzzle(today.year, today.day)
    return None


@dataclass(frozen=True)
class Account:
    name: str
    environment: dict[str, str]


@dataclass(frozen=True)
class SessionChoice:
    account: Account
    model: str


def environment_shared_by_every_account(dotenv: Path) -> dict[str, str]:
    saved = dotenv_values(dotenv)
    cookie = saved.get("AOC_SESSION")
    if not cookie:
        raise SystemExit(f"AOC_SESSION is missing from {dotenv}.")
    board = saved.get("AOC_BOARD_ID")
    return {
        **inherited_environment(),
        "AOC_SESSION": cookie,
        **({"AOC_BOARD_ID": board} if board else {}),
    }


def inherited_environment() -> dict[str, str]:
    return {name: os.environ[name] for name in INHERITED_VARIABLES if name in os.environ}


def account_from_credentials_command(model: str, shared: dict[str, str]) -> Account | None:
    try:
        command = subprocess.run(
            [str(CREDENTIALS_COMMAND), model, str(CREDENTIALS_TIME_LIMIT_SECONDS)],
            env=inherited_environment(),
            stdin=subprocess.DEVNULL,
            stdout=subprocess.PIPE,
            text=True,
            errors="replace",
            timeout=CREDENTIALS_TIME_LIMIT_SECONDS + SECONDS_TO_EXIT_AFTER_TERMINATE,
            check=False,
        )
    except (OSError, subprocess.TimeoutExpired) as failure:
        print(f"{now().isoformat()} the credentials command: {type(failure).__name__}")
        return None
    credentials = json_object(command.stdout) or {}
    name, token = credentials.get("account"), credentials.get("token")
    if command.returncode != 0 or not (isinstance(name, str) and isinstance(token, str) and token):
        print(f"{now().isoformat()} the credentials command: exit {command.returncode}, no token")
        return None
    return Account(
        name,
        {
            **shared,
            "CLAUDE_CODE_OAUTH_TOKEN": token,
            "CLAUDE_CONFIG_DIR": str(CONFIG_WITH_NOTHING_ON_A_REMOVABLE_VOLUME),
        },
    )


def choice_that_answers(shared: dict[str, str]) -> SessionChoice:
    login = Account(LOGIN_ON_THIS_MACHINE, shared)
    for model in MODELS_IN_ORDER:
        supplied = account_from_credentials_command(model, shared)
        for account in (supplied, login) if supplied else (login,):
            silence = reason_model_did_not_answer(account, model)
            print(f"{now().isoformat()} {model} on {account.name}: {silence or 'answers'}")
            if silence is None:
                return SessionChoice(account, model)
    return SessionChoice(login, MODELS_IN_ORDER[-1])


def reason_model_did_not_answer(account: Account, model: str) -> str | None:
    try:
        check = subprocess.run(
            [
                "claude",
                "-p",
                "Reply with the single word ok.",
                "--model",
                model,
                "--tools",
                "",
                "--output-format",
                "stream-json",
                "--verbose",
                *RUN_APART_FROM_ATTENDED_SETUP,
            ],
            cwd=ROOT,
            env=account.environment,
            stdin=subprocess.DEVNULL,
            capture_output=True,
            text=True,
            errors="replace",
            timeout=MODEL_CHECK_TIME_LIMIT_SECONDS,
            check=False,
        )
    except subprocess.TimeoutExpired:
        return f"no answer in {MODEL_CHECK_TIME_LIMIT_SECONDS} seconds"
    except OSError as not_started:
        return f"claude did not start: {not_started}"
    return silence_read_from(check.stdout or check.stderr, check.returncode, model)


def silence_read_from(output: str, exit_code: int, model: str) -> str | None:
    events = [event for line in output.split("\n") if (event := json_object(line)) is not None]
    results = [event for event in events if event.get("type") == "result"]
    if not results:
        return f"exit {exit_code}, said {output[:300]!r}"
    result = results[-1]
    usage_by_model = result.get("modelUsage")
    answered_by = list(usage_by_model) if isinstance(usage_by_model, dict) else []
    if exit_code != 0 or result.get("is_error") or not any(model in name for name in answered_by):
        return (
            f"exit {exit_code}, is_error {result.get('is_error')}, answered by "
            f"{answered_by}, said {str(result.get('result'))[:300]!r}"
        )
    return None


def json_object(line: str) -> dict[str, Any] | None:
    try:
        parsed = json.loads(line)
    except (ValueError, RecursionError):
        return None
    return parsed if isinstance(parsed, dict) else None


def run_attempt(
    puzzle: Puzzle, attempt: int, model: str, environment: dict[str, str], time_box: timedelta
) -> int:
    LOGS.mkdir(exist_ok=True)
    log = session_log(puzzle, attempt)
    set_aside_a_log_from_an_earlier_run(log)
    print(f"{now().isoformat()} attempt {attempt}: {model}, log {log}")
    with log.open("x") as live_record:
        session = subprocess.Popen(
            [
                "claude",
                "-p",
                f"/solve-day {puzzle.year} {puzzle.day}",
                "--model",
                model,
                "--effort",
                "high",
                "--permission-mode",
                "acceptEdits",
                "--permission-prompts",
                "none",
                "--max-budget-usd",
                str(MOST_A_SESSION_MAY_SPEND_USD),
                *RUN_APART_FROM_ATTENDED_SETUP,
                "--output-format",
                "stream-json",
                "--verbose",
            ],
            cwd=ROOT,
            env=environment,
            stdin=subprocess.DEVNULL,
            stdout=live_record,
            stderr=subprocess.STDOUT,
            start_new_session=True,
        )
        try:
            session.wait(timeout=time_box.total_seconds())
        except subprocess.TimeoutExpired:
            stop(session)
    print(f"{now().isoformat()} attempt {attempt} ended with exit code {session.returncode}")
    return session.returncode


def session_log(puzzle: Puzzle, attempt: int) -> Path:
    return LOGS / f"{puzzle.slug}-attempt{attempt}.jsonl"


def set_aside_a_log_from_an_earlier_run(log: Path) -> None:
    if log.is_symlink() or log.exists():
        log.rename(log.with_stem(f"{log.stem}-until-{now():%Y%m%dT%H%M%S}"))


def session_did_any_work(log: Path) -> bool:
    return log.exists() and '"type":"tool_use"' in log.read_text(errors="replace")


def unstage_what_an_earlier_session_left(root: Path = ROOT) -> None:
    reset = git(root, "reset", "-q")
    if reset.returncode != 0:
        print(f"{now().isoformat()} git reset: {reset.stderr.strip()[-300:]}")


def stop(session: subprocess.Popen[bytes]) -> None:
    os.killpg(session.pid, signal.SIGTERM)
    try:
        session.wait(timeout=SECONDS_TO_EXIT_AFTER_TERMINATE)
    except subprocess.TimeoutExpired:
        os.killpg(session.pid, signal.SIGKILL)
        session.wait()


def run_day(puzzle: Puzzle, first_time_box: timedelta = FIRST_ATTEMPT_TIME_BOX) -> None:
    try:
        run_attempts(puzzle, first_time_box)
    finally:
        push_commits_not_yet_upstream()
        if not puzzle.note_path.exists():
            stopped_by = sys.exc_info()[1]
            NOTES.mkdir(exist_ok=True)
            (NOTES / f"{puzzle.slug}-launcher.md").write_text(
                f"# {puzzle.slug}\n\nNo session left a result note. "
                + (f"The launcher stopped with: {stopped_by}\n\n" if stopped_by else "\n\n")
                + f"The answers tried are in `{puzzle.ledger_path.relative_to(ROOT)}` and any "
                f"sessions are in `logs/{puzzle.slug}-attempt*.jsonl`.\n"
            )


def run_attempts(puzzle: Puzzle, first_time_box: timedelta) -> None:
    shared = environment_shared_by_every_account(DOTENV)
    print(f"{now().isoformat()} {claude_version(shared)}")
    choice = choice_that_answers(shared)
    until_unlock = puzzle.unlock - now()
    if until_unlock > LONGEST_WAIT_FOR_UNLOCK:
        raise SystemExit(f"{puzzle.slug} does not unlock until {puzzle.unlock.isoformat()}.")
    time.sleep(max(0.0, until_unlock.total_seconds()))

    time_boxes = [first_time_box, SECOND_ATTEMPT_TIME_BOX]
    restarts_left = RESTARTS_AFTER_A_FAILED_START
    attempt = 0
    while time_boxes:
        attempt += 1
        if attempt > 1:
            choice = choice_that_answers(shared)
        unstage_what_an_earlier_session_left()
        started = now()
        print(f"{now().isoformat()} attempt {attempt} runs on {choice.account.name}")
        exit_code = run_attempt(
            puzzle, attempt, choice.model, choice.account.environment, time_boxes[0]
        )
        if puzzle.note_path.exists():
            return
        failed_to_start = (
            exit_code != 0
            and now() - started < min(FAILED_START, time_boxes[0])
            and not session_did_any_work(session_log(puzzle, attempt))
        )
        if failed_to_start and restarts_left:
            restarts_left -= 1
            print(
                f"{now().isoformat()} attempt {attempt} failed to start; pausing before a restart"
            )
            time.sleep(PAUSE_AFTER_A_FAILED_START.total_seconds())
        else:
            time_boxes.pop(0)


def push_commits_not_yet_upstream(root: Path = ROOT, dotenv: Path = DOTENV) -> None:
    try:
        outcome = outcome_of_a_push(root, dotenv_values(dotenv).get("AOC_SESSION"))
    except (OSError, ValueError, subprocess.TimeoutExpired) as failure:
        outcome = type(failure).__name__
    if outcome:
        print(f"{now().isoformat()} push: {outcome}")


def outcome_of_a_push(root: Path, cookie: str | None) -> str | None:
    fetched = git(root, "fetch", "--quiet", "origin")
    ends = git(root, "rev-parse", *ENDS_OF_WHAT_A_PUSH_SENDS)
    if failure := first_failure(fetched, ends):
        return failure
    published, to_push = ends.stdout.split()
    commits = f"{published}..{to_push}"
    objects = git(root, "rev-list", "--objects", "--no-object-names", commits)
    if objects.returncode == 0 and not objects.stdout.strip():
        return None
    if refusal := reason_to_push_nothing(root, commits, objects, cookie):
        return refusal
    pushed = git(root, "push", "--no-follow-tags", "origin", f"{to_push}:refs/heads/main")
    return f"exit {pushed.returncode}, {pushed.stderr.strip()[-300:]}"


def reason_to_push_nothing(
    root: Path, commits: str, objects: subprocess.CompletedProcess[str], cookie: str | None
) -> str | None:
    touched = git(root, "log", *NAMES_OF_EVERY_FILE_TOUCHED, commits)
    contents = git(root, "cat-file", "--batch", given=objects.stdout)
    if failure := first_failure(objects, touched, contents):
        return failure
    paths = set(touched.stdout.split("\0")) - {""}
    stray = sorted(path for path in paths if not FILE_A_SESSION_COMMITS.fullmatch(path))
    if stray:
        return f"not pushed, a commit not yet upstream touches {stray}"
    if not cookie:
        return "not pushed, no AOC_SESSION is known to look for"
    if cookie in contents.stdout:
        return "not pushed, a commit not yet upstream holds the session cookie"
    return None


def first_failure(*steps: subprocess.CompletedProcess[str]) -> str | None:
    return next(
        (f"not pushed, {step.stderr.strip()[-300:]}" for step in steps if step.returncode != 0),
        None,
    )


def git(root: Path, *arguments: str, given: str = "") -> subprocess.CompletedProcess[str]:
    return subprocess.run(
        ["git", *READING_ONLY_WHAT_A_PUSH_SENDS, *arguments],
        cwd=root,
        env={**os.environ, "GIT_COMMON_DIR": str(root / ".git")},
        input=given,
        capture_output=True,
        text=True,
        errors="replace",
        timeout=GIT_TIME_LIMIT_SECONDS,
        check=False,
    )


def claude_version(environment: dict[str, str]) -> str:
    try:
        version = subprocess.run(
            ["claude", "--version"],
            env=environment,
            capture_output=True,
            text=True,
            timeout=30,
            check=False,
        )
    except (OSError, subprocess.TimeoutExpired) as failure:
        return f"claude --version failed: {failure}"
    return f"claude {version.stdout.strip() or version.stderr.strip()}"
