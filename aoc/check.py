import ast
import re
import subprocess
import sys
import tokenize
from dataclasses import dataclass
from pathlib import Path

from aoc import results
from aoc.site import ROOT, Puzzle
from aoc.submit import Ledger, Verdict

TOOLS = Path(sys.executable).parent
PROJECT_SETTINGS = "pyproject.toml"
DAILY_FILE = re.compile(r"(day|test_day)\d\d\.py")
SOLUTION = re.compile(r"solutions/y(\d{4})/day(\d\d)\.py")
SOLUTION_TIME_LIMIT_SECONDS = 300
COMMENTS_ALLOWED_PER_FILE = 2
DOCUMENTED_NODES = (ast.Module, ast.ClassDef, ast.FunctionDef, ast.AsyncFunctionDef)
SETTINGS_PYTEST_WOULD_LOAD = ("conftest.py", "tests/conftest.py", "tests/y*/**/conftest.py")


@dataclass(frozen=True)
class FailedStep:
    name: str
    findings: str


def failed_steps(root: Path = ROOT) -> list[FailedStep]:
    committed = files_git_would_commit(root)
    python_files = [str(file) for file in committed if file.suffix == ".py"]
    daily = [file for file in committed if is_daily_work(file)]
    day_tests = [str(file) for file in daily if file.name.startswith("test_")]
    left_out = [str(file) for file in daily_files_on_disk(root) if file not in committed]
    tool_steps = {
        "format": [
            str(TOOLS / "ruff"),
            "format",
            "--config",
            PROJECT_SETTINGS,
            "--check",
            "--",
            *python_files,
        ],
        "lint": [
            str(TOOLS / "ruff"),
            "check",
            "--config",
            PROJECT_SETTINGS,
            "--output-format",
            "concise",
            "--",
            *python_files,
        ],
        "types": [
            str(TOOLS / "pyrefly"),
            "check",
            "--config",
            PROJECT_SETTINGS,
            *[flag for file in left_out for flag in ("--extend-project-excludes", file)],
        ],
        "tests": [
            sys.executable,
            "-m",
            "pytest",
            "-c",
            PROJECT_SETTINGS,
            "-q",
            "tests/runner",
            *day_tests,
        ],
    }
    failed = []
    for name, command in tool_steps.items():
        run = subprocess.run(command, cwd=root, capture_output=True, text=True, check=False)
        if run.returncode != 0:
            failed.append(FailedStep(name, (run.stdout + run.stderr).strip()))
    own_steps = {
        "staged": changed_since_staging(root),
        "layout": stray_files(daily, root),
        "comments": prose_findings([root / file for file in daily if file.suffix == ".py"], root),
        "answers": answers_the_site_did_not_accept(daily, root),
        "results": stale_results(root),
    }
    failed += [
        FailedStep(name, "\n".join(findings)) for name, findings in own_steps.items() if findings
    ]
    return failed


def files_git_would_commit(root: Path) -> list[Path]:
    listed = subprocess.run(
        ["git", "ls-files", "-z"], cwd=root, capture_output=True, text=True, check=True
    )
    return [Path(name) for name in listed.stdout.split("\0") if name and (root / name).is_file()]


def is_daily_work(file: Path) -> bool:
    return file.parts[0] == "solutions" or (
        file.parts[0] == "tests" and file.parts[1].startswith("y")
    )


def daily_files_on_disk(root: Path) -> list[Path]:
    return [
        file.relative_to(root)
        for file in sorted([*root.glob("solutions/**/*.py"), *root.glob("tests/y*/**/*.py")])
    ]


def changed_since_staging(root: Path) -> list[str]:
    staged = files_git_diff_names(root, "--cached")
    changed_on_disk = files_git_diff_names(root)
    return [
        f"{file}: changed since it was staged. Run git add on it again."
        for file in sorted(staged & changed_on_disk)
    ]


def files_git_diff_names(root: Path, *selection: str) -> set[str]:
    listed = subprocess.run(
        ["git", "diff", "--name-only", "-z", *selection],
        cwd=root,
        capture_output=True,
        text=True,
        check=True,
    )
    return {name for name in listed.stdout.split("\0") if name}


def stray_files(daily: list[Path], root: Path) -> list[str]:
    misnamed = [
        f"{file}: only dayDD.py and test_dayDD.py belong here. Scratch work goes in notes/."
        for file in daily
        if not DAILY_FILE.fullmatch(file.name)
    ]
    loaded_by_pytest = [
        f"{file.relative_to(root)}: pytest would load this. Only tests/runner has a conftest.py."
        for pattern in SETTINGS_PYTEST_WOULD_LOAD
        for file in sorted(root.glob(pattern))
    ]
    return misnamed + loaded_by_pytest


def answers_the_site_did_not_accept(daily: list[Path], root: Path) -> list[str]:
    findings: list[str] = []
    for file in daily:
        solution = SOLUTION.fullmatch(file.as_posix())
        if not solution:
            continue
        year, day = int(solution[1]), int(solution[2])
        accepted = {
            attempt.part: attempt.answer
            for attempt in Ledger.load(Puzzle(year, day).ledger_path).attempts
            if attempt.verdict is Verdict.RIGHT
        }
        if not accepted:
            continue
        try:
            run = subprocess.run(
                [sys.executable, "-m", f"solutions.y{year}.day{day:02}"],
                cwd=root,
                capture_output=True,
                text=True,
                timeout=SOLUTION_TIME_LIMIT_SECONDS,
                check=False,
            )
        except subprocess.TimeoutExpired:
            findings.append(f"{file}: still running after {SOLUTION_TIME_LIMIT_SECONDS} seconds.")
            continue
        if run.returncode != 0:
            findings.append(f"{file}: failed on the real input. {run.stderr.strip()[-300:]}")
            continue
        findings += answers_that_differ(file, accepted, run.stdout.split())
    return findings


def answers_that_differ(solution: Path, accepted: dict[int, str], printed: list[str]) -> list[str]:
    return [
        f"{solution}: prints {printed[part - 1] if part <= len(printed) else 'nothing'} "
        f"for part {part}, and the site accepted {answer}."
        for part, answer in sorted(accepted.items())
        if part > len(printed) or printed[part - 1] != answer
    ]


def stale_results(root: Path) -> list[str]:
    staged = subprocess.run(
        ["git", "show", f":{results.RESULTS.name}"],
        cwd=root,
        capture_output=True,
        text=True,
        check=False,
    ).stdout
    listed = [Puzzle(results.EVENT_YEAR, day) for day in results.days_listed(staged)]
    if any(not puzzle.ledger_path.exists() for puzzle in listed):
        return []
    if staged == results.results_page():
        return []
    page = results.RESULTS.name
    return [f"{page}: not what the answers sent give. Run scripts/results, then git add {page}."]


def prose_findings(files: list[Path], root: Path = ROOT) -> list[str]:
    findings: list[str] = []
    for file in files:
        shown = file.relative_to(root) if file.is_relative_to(root) else file
        try:
            tree = ast.parse(file.read_text())
            with file.open() as source:
                comment_lines = [
                    token.start[0]
                    for token in tokenize.generate_tokens(source.readline)
                    if token.type == tokenize.COMMENT
                ]
        except (SyntaxError, UnicodeDecodeError, tokenize.TokenError) as unreadable:
            findings.append(f"{shown}: cannot be read as Python ({unreadable}).")
            continue
        findings += [
            f"{shown}:{node.body[0].lineno}: a docstring. Names and types say it instead."
            for node in ast.walk(tree)
            if isinstance(node, DOCUMENTED_NODES) and ast.get_docstring(node) is not None
        ]
        if len(comment_lines) > COMMENTS_ALLOWED_PER_FILE:
            findings.append(
                f"{shown}: {len(comment_lines)} comment lines (lines "
                f"{', '.join(map(str, comment_lines))}). A file keeps at most "
                f"{COMMENTS_ALLOWED_PER_FILE}, each naming a trap that a name cannot carry."
            )
    return findings
