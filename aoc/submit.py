import json
import re
import subprocess
import sys
import time
from collections.abc import Callable
from dataclasses import asdict, dataclass, field
from datetime import datetime, timedelta
from enum import StrEnum
from pathlib import Path

import httpx

from aoc.site import ROOT, NotSignedInError, Puzzle, now, parse

WRONG_ANSWERS_ALLOWED = 5
POSTS_PER_ANSWER = 3
WAIT_WHEN_SITE_NAMES_NONE = 60
EXAMPLES_TIME_LIMIT_SECONDS = 300
LENIENT_WHILE_RACING = ("-o", "strict=false", "-o", "empty_parameter_set_mark=skip")

Sleep = Callable[[float], None]
Clock = Callable[[], datetime]
ExamplesGate = Callable[[Puzzle, int], str | None]


class Verdict(StrEnum):
    PENDING = "pending"
    RIGHT = "right"
    WRONG = "wrong"


class Outcome(StrEnum):
    RIGHT = "right"
    WRONG = "wrong"
    REFUSED = "refused"
    SITE_PROBLEM = "site problem"


class ReplyKind(StrEnum):
    RIGHT = "right"
    WRONG = "wrong"
    TOO_SOON = "too soon"
    PART_NOT_OPEN = "part not open"
    UNRECOGNISED = "unrecognised"


@dataclass
class Attempt:
    part: int
    answer: str
    at: str
    verdict: Verdict
    site_said: str = ""


@dataclass
class Ledger:
    attempts: list[Attempt] = field(default_factory=list)
    not_before: str | None = None

    @classmethod
    def load(cls, path: Path) -> "Ledger":
        if not path.exists():
            return cls()
        saved = json.loads(path.read_text())
        return cls(
            attempts=[
                Attempt(
                    part=attempt["part"],
                    answer=attempt["answer"],
                    at=attempt["at"],
                    verdict=Verdict(attempt["verdict"]),
                    site_said=attempt["site_said"],
                )
                for attempt in saved["attempts"]
            ],
            not_before=saved["not_before"],
        )

    def save(self, path: Path) -> None:
        path.parent.mkdir(parents=True, exist_ok=True)
        being_written = path.with_suffix(".json.tmp")
        being_written.write_text(json.dumps(asdict(self), indent=2) + "\n")
        being_written.replace(path)

    def for_part(self, part: int) -> list[Attempt]:
        return [attempt for attempt in self.attempts if attempt.part == part]


@dataclass(frozen=True)
class Reply:
    kind: ReplyKind
    text: str
    wait_seconds: int = 0


@dataclass(frozen=True)
class Candidate:
    puzzle: Puzzle
    part: int
    answer: str


@dataclass(frozen=True)
class Submission:
    outcome: Outcome
    message: str


def submit(
    candidate: Candidate,
    http: httpx.Client,
    examples_gate: ExamplesGate,
    *,
    clock: Clock = now,
    sleep: Sleep = time.sleep,
) -> Submission:
    puzzle, part, answer = candidate.puzzle, candidate.part, candidate.answer.strip()
    ledger = Ledger.load(puzzle.ledger_path)
    refusal = reason_to_refuse(puzzle, part, answer, ledger, examples_gate)
    if refusal is not None:
        return Submission(Outcome.REFUSED, refusal)

    attempt = Attempt(part=part, answer=answer, at="", verdict=Verdict.PENDING)
    reply = Reply(ReplyKind.TOO_SOON, "")
    for _ in range(POSTS_PER_ANSWER):
        wait_out(ledger.not_before, clock, sleep)
        attempt.at = clock().isoformat()
        ledger.attempts.append(attempt)
        ledger.save(puzzle.ledger_path)
        try:
            response = http.post(
                f"{puzzle.url}/answer", data={"level": str(part), "answer": answer}
            )
        except httpx.TransportError as no_verdict:
            ledger.attempts.remove(attempt)
            ledger.save(puzzle.ledger_path)
            return Submission(
                Outcome.SITE_PROBLEM,
                f"No verdict came back ({type(no_verdict).__name__}). Run scripts/fetch: if "
                f"part {part} is not shown as solved, submit the same answer again.",
            )
        if response.is_server_error:
            ledger.attempts.remove(attempt)
            ledger.save(puzzle.ledger_path)
            return Submission(
                Outcome.SITE_PROBLEM,
                f"The site answered {response.status_code} and gave no verdict. Run "
                f"scripts/fetch to check part {part} is still open, then submit again.",
            )
        response.raise_for_status()
        reply = read_reply(response.text)
        if reply.kind is not ReplyKind.TOO_SOON:
            break
        ledger.attempts.remove(attempt)
        ledger.not_before = (clock() + timedelta(seconds=reply.wait_seconds + 1)).isoformat()
        ledger.save(puzzle.ledger_path)
    if reply.kind is ReplyKind.TOO_SOON:
        return Submission(Outcome.SITE_PROBLEM, f"The site kept asking for a wait: {reply.text}")

    attempt.site_said = reply.text
    match reply.kind:
        case ReplyKind.RIGHT:
            attempt.verdict = Verdict.RIGHT
            submission = Submission(Outcome.RIGHT, f"Part {part} accepted: {answer} is right.")
        case ReplyKind.WRONG:
            attempt.verdict = Verdict.WRONG
            ledger.not_before = (clock() + timedelta(seconds=reply.wait_seconds)).isoformat()
            wrong_so_far = sum(a.verdict is Verdict.WRONG for a in ledger.for_part(part))
            submission = Submission(
                Outcome.WRONG,
                f"Wrong answer {wrong_so_far} of {WRONG_ANSWERS_ALLOWED} allowed for part {part}. "
                f"The site said: {reply.text} "
                f"The next submission waits out the {reply.wait_seconds} seconds itself.",
            )
        case ReplyKind.PART_NOT_OPEN:
            ledger.attempts.remove(attempt)
            submission = Submission(
                Outcome.SITE_PROBLEM,
                f"The site is not taking answers for part {part}: {reply.text} "
                "Run scripts/fetch to see which parts are solved.",
            )
        case _:
            submission = Submission(
                Outcome.SITE_PROBLEM,
                f"The site's reply was not recognised, so {answer} stays marked as sent. "
                f"Run scripts/fetch to see whether part {part} is now solved. "
                f"The site said: {reply.text}",
            )
    ledger.save(puzzle.ledger_path)
    return submission


def reason_to_refuse(
    puzzle: Puzzle, part: int, answer: str, ledger: Ledger, examples_gate: ExamplesGate
) -> str | None:
    if not answer:
        return "The answer is empty."
    earlier = ledger.for_part(part)
    for attempt in earlier:
        if attempt.verdict is Verdict.RIGHT:
            return f"Part {part} is already solved with {attempt.answer}."
        if attempt.answer == answer and attempt.verdict is Verdict.WRONG:
            return f"{answer} was already tried for part {part} and was wrong."
        if attempt.answer == answer:
            return (
                f"{answer} was already sent for part {part} and its verdict is unknown. "
                "Run scripts/fetch: if the part is shown as solved, it was right. If not, "
                "do not send it again: record it under Left for George in the result note."
            )
    if sum(attempt.verdict is Verdict.WRONG for attempt in earlier) >= WRONG_ANSWERS_ALLOWED:
        return (
            f"Part {part} has had {WRONG_ANSWERS_ALLOWED} wrong answers. Stop submitting this "
            "part and record it as unfinished in the result note."
        )
    return examples_gate(puzzle, part)


def worked_examples_gate(puzzle: Puzzle, part: int) -> str | None:
    if not puzzle.tests_path.exists():
        return f"{puzzle.tests_path.relative_to(ROOT)} does not exist, so no worked example passed."
    try:
        run = subprocess.run(
            [
                sys.executable,
                "-m",
                "pytest",
                str(puzzle.tests_path),
                "-k",
                f"part{part}",
                "-q",
                *LENIENT_WHILE_RACING,
            ],
            cwd=ROOT,
            capture_output=True,
            text=True,
            timeout=EXAMPLES_TIME_LIMIT_SECONDS,
            check=False,
        )
    except subprocess.TimeoutExpired:
        return f"The part {part} examples ran past {EXAMPLES_TIME_LIMIT_SECONDS} seconds."
    if run.returncode == 0 and re.search(r"\d+ passed", run.stdout):
        return None
    return (
        f"The worked examples for part {part} have not passed, so nothing was sent. "
        f"Tests for a part carry part{part} in their names.\n{run.stdout[-1500:]}"
    )


def wait_out(not_before: str | None, clock: Clock, sleep: Sleep) -> None:
    if not_before is None:
        return
    remaining = (datetime.fromisoformat(not_before) - clock()).total_seconds()
    if remaining > 0:
        sleep(remaining)


def read_reply(html: str) -> Reply:
    page = parse(html)
    article = page.find("article")
    text = " ".join((article or page).get_text().split())
    if "please identify yourself" in text:
        raise NotSignedInError()
    if "That's the right answer" in text:
        return Reply(ReplyKind.RIGHT, text)
    if "not the right answer" in text:
        stated = re.search(r"wait (one|\d+) minutes?", text)
        minutes = 1 if stated is None or stated[1] == "one" else int(stated[1])
        wait = WAIT_WHEN_SITE_NAMES_NONE if stated is None else minutes * 60
        return Reply(ReplyKind.WRONG, text, wait)
    if "answer too recently" in text:
        left = re.search(r"You have (?:(\d+)m )?(\d+)s left", text)
        wait = WAIT_WHEN_SITE_NAMES_NONE if left is None else int(left[1] or 0) * 60 + int(left[2])
        return Reply(ReplyKind.TOO_SOON, text, wait)
    if "solving the right level" in text:
        return Reply(ReplyKind.PART_NOT_OPEN, text)
    return Reply(ReplyKind.UNRECOGNISED, text[:600])
