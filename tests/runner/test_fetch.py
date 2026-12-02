from datetime import timedelta

import httpx
import pytest

from aoc.fetch import fetch
from aoc.site import NotSignedInError, Puzzle, SiteError
from tests.runner.conftest import FakeTime, site_answering

SIGNED_IN = '<div class="user">George <span class="star-count">3*</span></div>'
PART_ONE = (
    '<article class="day-desc"><h2>--- Day 3: Widgets ---</h2>'
    "<p>Count them.</p><pre><code>a&lt;b\n<em>c</em>d\n</code></pre></article>"
)
PART_TWO = (
    '<article class="day-desc"><h2 id="part2">--- Part Two ---</h2>'
    "<pre><code>xyz\n</code></pre></article>"
)


def page(*main: str, signed_in: bool = True) -> str:
    return f"<body>{SIGNED_IN if signed_in else ''}<main>{''.join(main)}</main></body>"


def test_first_fetch_saves_the_puzzle_its_example_blocks_and_the_input(
    puzzle: Puzzle, long_after_unlock: FakeTime
) -> None:
    def site(request: httpx.Request) -> httpx.Response:
        if request.url.path.endswith("/input"):
            return httpx.Response(200, text="1\n2\n3\n")
        return httpx.Response(200, text=page(PART_ONE))

    fetched = fetch(puzzle, site_answering(site), long_after_unlock.clock, long_after_unlock.sleep)

    assert fetched.parts_visible == 1
    assert fetched.accepted_answers == []
    assert fetched.input_line_count == 3
    assert puzzle.input_path.read_text() == "1\n2\n3\n"
    assert (puzzle.examples_dir / "01.txt").read_text() == "a<b\ncd\n"
    assert "Count them." in puzzle.puzzle_path.read_text()
    assert "star-count" not in puzzle.puzzle_path.read_text()


def test_second_fetch_reads_part_two_and_does_not_download_the_input_again(
    puzzle: Puzzle, long_after_unlock: FakeTime
) -> None:
    paths_requested: list[str] = []
    solved = "<p>Your puzzle answer was <code>42</code>.</p>"

    def site(request: httpx.Request) -> httpx.Response:
        paths_requested.append(request.url.path)
        if request.url.path.endswith("/input"):
            return httpx.Response(200, text="1\n")
        return httpx.Response(200, text=page(PART_ONE, solved, PART_TWO))

    http = site_answering(site)
    fetch(puzzle, http, long_after_unlock.clock, long_after_unlock.sleep)
    fetched = fetch(puzzle, http, long_after_unlock.clock, long_after_unlock.sleep)

    assert fetched.parts_visible == 2
    assert fetched.accepted_answers == ["42"]
    assert fetched.example_count == 2
    assert (puzzle.examples_dir / "02.txt").read_text() == "xyz\n"
    assert paths_requested.count("/2025/day/3/input") == 1
    assert paths_requested.count("/2025/day/3") == 2
    saved = puzzle.puzzle_path.read_text()
    assert saved.index("Widgets") < saved.index("Your puzzle answer was") < saved.index("Part Two")


def test_no_request_is_made_until_two_seconds_after_the_unlock(puzzle: Puzzle) -> None:
    time = FakeTime(puzzle.unlock - timedelta(seconds=10))
    requested_at = []

    def site(request: httpx.Request) -> httpx.Response:
        requested_at.append(time.clock())
        return httpx.Response(200, text=page(PART_ONE))

    fetch(puzzle, site_answering(site), time.clock, time.sleep)

    assert min(requested_at) == puzzle.unlock + timedelta(seconds=2)


def test_a_fetch_long_before_the_unlock_is_refused_without_a_request(puzzle: Puzzle) -> None:
    time = FakeTime(puzzle.unlock - timedelta(hours=1))

    def site(request: httpx.Request) -> httpx.Response:
        raise AssertionError("the site was asked before the unlock")

    with pytest.raises(SiteError, match="does not unlock"):
        fetch(puzzle, site_answering(site), time.clock, time.sleep)
    assert time.sleeps == []


def test_a_missing_page_is_retried_every_five_seconds_and_never_cached(
    puzzle: Puzzle, long_after_unlock: FakeTime
) -> None:
    replies = iter([httpx.Response(404, text="Please don't repeatedly request this endpoint")] * 2)

    def site(request: httpx.Request) -> httpx.Response:
        if request.url.path.endswith("/input"):
            return httpx.Response(200, text="1\n")
        return next(replies, httpx.Response(200, text=page(PART_ONE)))

    fetch(puzzle, site_answering(site), long_after_unlock.clock, long_after_unlock.sleep)

    assert long_after_unlock.sleeps == [5, 5]
    assert "repeatedly" not in puzzle.puzzle_path.read_text()


def test_retries_stop_after_five_minutes(puzzle: Puzzle, long_after_unlock: FakeTime) -> None:
    def site(request: httpx.Request) -> httpx.Response:
        return httpx.Response(404)

    with pytest.raises(SiteError, match="still answered 404"):
        fetch(puzzle, site_answering(site), long_after_unlock.clock, long_after_unlock.sleep)
    assert sum(long_after_unlock.sleeps) == 300
    assert not puzzle.puzzle_path.exists()


def test_a_signed_out_page_is_not_cached(puzzle: Puzzle, long_after_unlock: FakeTime) -> None:
    def site(request: httpx.Request) -> httpx.Response:
        return httpx.Response(200, text=page(PART_ONE, signed_in=False))

    with pytest.raises(NotSignedInError):
        fetch(puzzle, site_answering(site), long_after_unlock.clock, long_after_unlock.sleep)
    assert not puzzle.puzzle_path.exists()
    assert not puzzle.input_path.exists()


def test_a_page_for_another_day_is_not_cached(puzzle: Puzzle, long_after_unlock: FakeTime) -> None:
    def site(request: httpx.Request) -> httpx.Response:
        return httpx.Response(200, text=page(PART_ONE.replace("Day 3:", "Day 4:")))

    with pytest.raises(SiteError, match="day 3"):
        fetch(puzzle, site_answering(site), long_after_unlock.clock, long_after_unlock.sleep)
    assert not puzzle.puzzle_path.exists()


def test_an_input_refused_for_want_of_a_sign_in_is_not_cached(
    puzzle: Puzzle, long_after_unlock: FakeTime
) -> None:
    def site(request: httpx.Request) -> httpx.Response:
        if request.url.path.endswith("/input"):
            return httpx.Response(400, text="Puzzle inputs differ by user. Please log in")
        return httpx.Response(200, text=page(PART_ONE))

    with pytest.raises(NotSignedInError):
        fetch(puzzle, site_answering(site), long_after_unlock.clock, long_after_unlock.sleep)
    assert not puzzle.input_path.exists()


def test_a_server_error_at_the_unlock_is_retried(
    puzzle: Puzzle, long_after_unlock: FakeTime
) -> None:
    replies = iter([httpx.Response(503)])

    def site(request: httpx.Request) -> httpx.Response:
        if request.url.path.endswith("/input"):
            return httpx.Response(200, text="1\n")
        return next(replies, httpx.Response(200, text=page(PART_ONE)))

    fetch(puzzle, site_answering(site), long_after_unlock.clock, long_after_unlock.sleep)

    assert long_after_unlock.sleeps == [5]
    assert puzzle.puzzle_path.exists()


def test_a_dropped_connection_at_the_unlock_is_retried(
    puzzle: Puzzle, long_after_unlock: FakeTime
) -> None:
    failures = iter([httpx.ReadTimeout("slow"), httpx.ConnectError("refused")])

    def site(request: httpx.Request) -> httpx.Response:
        if request.url.path.endswith("/input"):
            return httpx.Response(200, text="1\n")
        failure = next(failures, None)
        if failure is not None:
            raise failure
        return httpx.Response(200, text=page(PART_ONE))

    fetch(puzzle, site_answering(site), long_after_unlock.clock, long_after_unlock.sleep)

    assert long_after_unlock.sleeps == [5, 5]
    assert puzzle.puzzle_path.exists()
