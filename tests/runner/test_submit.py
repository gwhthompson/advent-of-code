from pathlib import Path

import httpx
import pytest

from aoc import site, submit
from aoc.site import NotSignedInError, Puzzle
from aoc.submit import (
    Candidate,
    Ledger,
    Outcome,
    ReplyKind,
    Submission,
    Verdict,
    read_reply,
    worked_examples_gate,
)
from tests.runner.conftest import FakeTime, site_answering

RIGHT = "<main><article><p>That's the right answer! You are one gold star closer.</p></article>"
WRONG = (
    "<main><article><p>That's not the right answer; your answer is too high. "
    "Please wait one minute before trying again.</p></article></main>"
)
WRONG_AFTER_SEVERAL = (
    "<main><article><p>That's not the right answer. Because you have guessed incorrectly "
    "4 times on this puzzle, please wait 5 minutes before trying again.</p></article></main>"
)
TOO_SOON = (
    "<main><article><p>You gave an answer too recently; you have to wait after submitting "
    "an answer before trying again. You have 4m 32s left to wait.</p></article></main>"
)
PART_NOT_OPEN = (
    "<main><article><p>You don't seem to be solving the right level. "
    "Did you already complete it?</p></article></main>"
)
SIGNED_OUT = "<main><article><p>To play, please identify yourself via one of these services"


def examples_pass(puzzle: Puzzle, part: int) -> None:
    return None


class Site:
    def __init__(self, *replies: str) -> None:
        self.replies = iter(replies)
        self.answers_posted: list[str] = []

    def __call__(self, request: httpx.Request) -> httpx.Response:
        assert request.url.path == "/2025/day/3/answer"
        posted = dict(pair.split("=") for pair in request.content.decode().split("&"))
        self.answers_posted.append(posted["answer"])
        return httpx.Response(200, text=next(self.replies))


def send(
    puzzle: Puzzle, answer: str, replies: Site, time: FakeTime, *, part: int = 1
) -> Submission:
    return submit.submit(
        Candidate(puzzle, part, answer),
        site_answering(replies),
        examples_pass,
        clock=time.clock,
        sleep=time.sleep,
    )


def test_nothing_is_posted_until_the_worked_examples_pass(
    puzzle: Puzzle, long_after_unlock: FakeTime
) -> None:
    replies = Site()

    def examples_fail(puzzle: Puzzle, part: int) -> str:
        return "examples fail"

    refused = submit.submit(
        Candidate(puzzle, 1, "7"),
        site_answering(replies),
        examples_fail,
        clock=long_after_unlock.clock,
        sleep=long_after_unlock.sleep,
    )

    assert refused.outcome is Outcome.REFUSED
    assert replies.answers_posted == []
    assert not puzzle.ledger_path.exists()


def test_a_right_answer_is_recorded_and_the_part_is_then_closed(
    puzzle: Puzzle, long_after_unlock: FakeTime
) -> None:
    replies = Site(RIGHT)

    assert send(puzzle, " 7\n", replies, long_after_unlock).outcome is Outcome.RIGHT
    again = send(puzzle, "8", replies, long_after_unlock)

    assert again.outcome is Outcome.REFUSED
    assert replies.answers_posted == ["7"]
    assert Ledger.load(puzzle.ledger_path).attempts[0].verdict is Verdict.RIGHT


def test_a_wrong_answer_is_never_posted_twice(puzzle: Puzzle, long_after_unlock: FakeTime) -> None:
    replies = Site(WRONG)

    wrong = send(puzzle, "7", replies, long_after_unlock)
    repeat = send(puzzle, "7", replies, long_after_unlock)

    assert wrong.outcome is Outcome.WRONG
    assert "too high" in wrong.message
    assert repeat.outcome is Outcome.REFUSED
    assert replies.answers_posted == ["7"]


def test_the_next_answer_waits_out_the_delay_the_site_stated(
    puzzle: Puzzle, long_after_unlock: FakeTime
) -> None:
    replies = Site(WRONG_AFTER_SEVERAL, RIGHT)

    send(puzzle, "7", replies, long_after_unlock)
    long_after_unlock.sleep(100)
    long_after_unlock.sleeps.clear()
    accepted = send(puzzle, "8", replies, long_after_unlock)

    assert accepted.outcome is Outcome.RIGHT
    assert long_after_unlock.sleeps == [200]


def test_an_answer_sent_too_soon_is_sent_again_after_the_wait_and_not_counted(
    puzzle: Puzzle, long_after_unlock: FakeTime
) -> None:
    replies = Site(TOO_SOON, WRONG)

    wrong = send(puzzle, "7", replies, long_after_unlock)

    assert replies.answers_posted == ["7", "7"]
    assert long_after_unlock.sleeps == [273]
    assert wrong.message.startswith("Wrong answer 1 of 5")
    assert len(Ledger.load(puzzle.ledger_path).attempts) == 1


def test_a_part_stops_taking_answers_after_five_wrong_ones(
    puzzle: Puzzle, long_after_unlock: FakeTime
) -> None:
    replies = Site(*[WRONG] * 5)

    for answer in "12345":
        send(puzzle, answer, replies, long_after_unlock)
    sixth = send(puzzle, "6", replies, long_after_unlock)
    other_part = send(puzzle, "6", Site(RIGHT), long_after_unlock, part=2)

    assert sixth.outcome is Outcome.REFUSED
    assert replies.answers_posted == list("12345")
    assert other_part.outcome is Outcome.RIGHT


def test_an_answer_for_a_part_that_is_not_open_is_not_counted(
    puzzle: Puzzle, long_after_unlock: FakeTime
) -> None:
    not_open = send(puzzle, "7", Site(PART_NOT_OPEN), long_after_unlock, part=2)

    assert not_open.outcome is Outcome.SITE_PROBLEM
    assert Ledger.load(puzzle.ledger_path).attempts == []


def test_an_answer_with_an_unreadable_verdict_stays_marked_as_sent(
    puzzle: Puzzle, long_after_unlock: FakeTime
) -> None:
    unreadable = send(puzzle, "7", Site("<main><article>Snow!</article>"), long_after_unlock)
    repeat = send(puzzle, "7", Site(), long_after_unlock)

    assert unreadable.outcome is Outcome.SITE_PROBLEM
    assert repeat.outcome is Outcome.REFUSED
    assert "verdict is unknown" in repeat.message


def test_an_answer_that_never_left_can_be_sent_again(
    puzzle: Puzzle, long_after_unlock: FakeTime
) -> None:
    def unreachable(request: httpx.Request) -> httpx.Response:
        raise httpx.ConnectError("no route")

    unsent = submit.submit(
        Candidate(puzzle, 1, "7"),
        site_answering(unreachable),
        examples_pass,
        clock=long_after_unlock.clock,
        sleep=long_after_unlock.sleep,
    )

    assert unsent.outcome is Outcome.SITE_PROBLEM
    assert send(puzzle, "7", Site(RIGHT), long_after_unlock).outcome is Outcome.RIGHT


def test_a_rejected_cookie_is_reported_as_such(puzzle: Puzzle, long_after_unlock: FakeTime) -> None:
    with pytest.raises(NotSignedInError):
        send(puzzle, "7", Site(SIGNED_OUT), long_after_unlock)


@pytest.mark.parametrize(
    ("reply", "kind", "wait_seconds"),
    [
        (RIGHT, ReplyKind.RIGHT, 0),
        (WRONG, ReplyKind.WRONG, 60),
        (WRONG_AFTER_SEVERAL, ReplyKind.WRONG, 300),
        (TOO_SOON, ReplyKind.TOO_SOON, 272),
        (TOO_SOON.replace("4m 32s", "45s"), ReplyKind.TOO_SOON, 45),
        (PART_NOT_OPEN, ReplyKind.PART_NOT_OPEN, 0),
    ],
)
def test_each_reply_the_site_gives_is_read(reply: str, kind: ReplyKind, wait_seconds: int) -> None:
    read = read_reply(reply)

    assert (read.kind, read.wait_seconds) == (kind, wait_seconds)


def test_the_gate_passes_a_part_only_when_one_of_its_examples_ran_and_passed(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    monkeypatch.setattr(site, "ROOT", tmp_path)
    monkeypatch.setattr(submit, "ROOT", tmp_path)
    puzzle = Puzzle(2025, 3)
    assert "does not exist" in (worked_examples_gate(puzzle, 1) or "")

    puzzle.tests_path.parent.mkdir(parents=True)
    puzzle.tests_path.write_text(
        "def test_part1_example():\n    assert True\n\n"
        "def test_part2_example():\n    assert False\n"
    )

    assert worked_examples_gate(puzzle, 1) is None
    assert "have not passed" in (worked_examples_gate(puzzle, 2) or "")

    puzzle.tests_path.write_text("def test_part1_example():\n    assert True\n")
    assert "have not passed" in (worked_examples_gate(puzzle, 2) or "")


def test_an_answer_met_by_a_server_error_can_be_sent_again(
    puzzle: Puzzle, long_after_unlock: FakeTime
) -> None:
    def overloaded(request: httpx.Request) -> httpx.Response:
        return httpx.Response(502)

    unjudged = submit.submit(
        Candidate(puzzle, 1, "7"),
        site_answering(overloaded),
        examples_pass,
        clock=long_after_unlock.clock,
        sleep=long_after_unlock.sleep,
    )

    assert unjudged.outcome is Outcome.SITE_PROBLEM
    assert send(puzzle, "7", Site(RIGHT), long_after_unlock).outcome is Outcome.RIGHT


@pytest.mark.parametrize("lost", [httpx.ConnectTimeout, httpx.ReadTimeout, httpx.PoolTimeout])
def test_an_answer_whose_request_timed_out_can_be_sent_again(
    puzzle: Puzzle, long_after_unlock: FakeTime, lost: type[httpx.TimeoutException]
) -> None:
    def timing_out(request: httpx.Request) -> httpx.Response:
        raise lost("slow at the unlock")

    unjudged = submit.submit(
        Candidate(puzzle, 1, "7"),
        site_answering(timing_out),
        examples_pass,
        clock=long_after_unlock.clock,
        sleep=long_after_unlock.sleep,
    )

    assert unjudged.outcome is Outcome.SITE_PROBLEM
    assert send(puzzle, "7", Site(RIGHT), long_after_unlock).outcome is Outcome.RIGHT
