import re
from datetime import datetime, timedelta

from aoc.launcher import EVENT_DAYS, EVENT_YEAR
from aoc.site import ROOT, Puzzle
from aoc.submit import Ledger, Verdict

RESULTS = ROOT / "RESULTS.md"
PARTS = (1, 2)
HEADING = (
    f"# Results, {EVENT_YEAR}\n\n"
    "Each time runs from the puzzle's unlock to the accepted answer. `scripts/results` builds "
    "this page from the record of answers sent, and `scripts/check` refuses a stale one.\n\n"
    "| Day | Part one | Answers sent | Part two | Answers sent |\n"
    "|---|---|---|---|---|\n"
)
DAY_OF_A_ROW = re.compile(r"^\| (\d+) \|", re.MULTILINE)
NOT_SOLVED = "not solved"
LAST_STAR = "no puzzle"


def results_page() -> str:
    rows: list[str] = []
    for day in EVENT_DAYS:
        puzzle = Puzzle(EVENT_YEAR, day)
        ledger = Ledger.load(puzzle.ledger_path)
        if ledger.attempts:
            cells = [cell for part in PARTS for cell in star_cells(puzzle, ledger, part)]
            rows.append(f"| {day} | {' | '.join(cells)} |\n")
    return HEADING + "".join(rows)


def star_cells(puzzle: Puzzle, ledger: Ledger, part: int) -> tuple[str, str]:
    sent = ledger.for_part(part)
    accepted = [attempt for attempt in sent if attempt.verdict is Verdict.RIGHT]
    if accepted:
        after_unlock = datetime.fromisoformat(accepted[0].at) - puzzle.unlock
        return str(timedelta(seconds=int(after_unlock.total_seconds()))), str(len(sent))
    if puzzle.day == EVENT_DAYS[-1] and part == PARTS[-1]:
        return LAST_STAR, str(len(sent))
    return NOT_SOLVED, str(len(sent))


def days_listed(page: str) -> list[int]:
    return [int(day) for day in DAY_OF_A_ROW.findall(page)]
