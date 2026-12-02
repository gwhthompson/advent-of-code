# Advent of Code runner

- `scripts/check` is the one check: ruff format, ruff lint, pyrefly, the layout and comment rules, the tests, each committed day run on its real input against the answers the site accepted, and `RESULTS.md` rebuilt and compared. It covers the files git tracks or has staged, so a day left unfinished on disk never fails it. A git pre-commit hook runs it, so a commit that fails it is refused. After a fresh clone, switch the hook on with `git config core.hooksPath scripts/hooks`. The day tests read `.cache/`, so it passes only where those days have been fetched. A day with no accepted answers in `.cache/` is not run.
- `.cache/`, `logs/` and `notes/` are never committed. Puzzle text, examples and inputs live only in `.cache/`, and no committed file quotes them. A test loads an example block with `aoc.data.example` and an example given inside a sentence with `aoc.data.inline_example`.
- `notes/` holds one result note per day and the build record. Read the latest note before changing the runner.
- A day is solved by `/solve-day YEAR DAY`, which `scripts/run-day` starts under launchd with `runner/settings.json`. The session commits the day and the launcher pushes it. The launcher pushes nothing while a commit not yet on GitHub touches any file but a day's solution, its test and `RESULTS.md`, so a change to anything else is pushed by hand before the next run.

## Code standard

This holds for the runner, the solutions and the tests.

- Every parameter and every return is typed, test functions and fixtures included. Parsed input gets a named type, a frozen dataclass or a `NamedTuple`, never a bare tuple read by position.
- Names say what a thing is in the puzzle's own words: `machine`, `button`, `joltage`, never `m`, `b` or `xs`. A single letter is for a coordinate or a counter only.
- A number the puzzle gives is a named constant: `DIAL_SIZE = 100`.
- No docstrings in solutions or tests. A file keeps at most two one-line comments, each for a trap a name cannot carry.
- A solution file holds only what computes its two answers, and its `__main__` block prints those two answers and nothing else. A second method written to cross-check an answer lives in the test file.
- Tests: one case per worked example, a table of cases as `pytest.mark.parametrize` with `pytest.param(..., id="...")`, one assertion per test, and test names that read as a sentence.
- No `noqa`, no `type: ignore` and no new ignore in `pyproject.toml` to get past the check. Fix the code.
