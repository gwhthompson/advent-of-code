from collections.abc import Generator
from contextlib import contextmanager

import httpx
import pytest
from typer.testing import CliRunner

from aoc import cli, submit
from aoc.submit import Candidate, ExamplesGate, Outcome, Submission


def test_a_negative_answer_reaches_submit_and_each_outcome_has_its_exit_code(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    answers_received: list[str] = []

    @contextmanager
    def no_site() -> Generator[None]:
        yield None

    def record(candidate: Candidate, http: httpx.Client, examples_gate: ExamplesGate) -> Submission:
        answers_received.append(candidate.answer)
        return Submission(Outcome.WRONG, "too low")

    monkeypatch.setattr(cli, "site_or_exit", no_site)
    monkeypatch.setattr(submit, "submit", record)

    run = CliRunner().invoke(cli.app, ["submit", "2025", "3", "1", "-42"])

    assert answers_received == ["-42"]
    assert run.exit_code == cli.EXIT_CODES[Outcome.WRONG]
    assert "WRONG: too low" in run.output
