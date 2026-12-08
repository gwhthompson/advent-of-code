# Advent of Code

A Claude Code session solves each 2026 puzzle on my machine with nobody present, and this repository is the code that runs it. On five of the first seven days both stars were in within 62 seconds of the unlock, and every answer sent was right first time.

## What this is

A scheduled job starts ten minutes before each puzzle unlocks. At the unlock it starts a session, which reads the puzzle, writes the worked examples as tests and solves both parts. The session submits the answers on my account and commits its solution here.

I play on one private board. Its rules allow AI, and I've told the board that my entries are automated.

Advent of Code's own answer to ["Should I use AI to solve Advent of Code puzzles?"](https://adventofcode.com/about#faq_ai) is no. The same page says that what is allowed on a private leaderboard is for the people who run it.

Before the event the runner solved all twelve 2025 days and the first six of 2024 as practice. That was 35 stars, with every answer it sent right first time. Those solutions are not in this repository.

## Results

[RESULTS.md](RESULTS.md) gives the time from the unlock to each star, and how many answers were sent for each part. `scripts/results` builds it from the record of answers sent, and the session runs that before each day's commit.

## What keeps the session in bounds

Nobody can approve or refuse anything while the session runs, so each limit is set before it starts.

| Limit | What it stops | Where it lives |
|---|---|---|
| A sandbox with one allowed host | The session's commands reach `adventofcode.com` and nothing else. Web search, web fetch and subagents are denied as well. | `runner/settings.json` |
| Locked files | The session cannot change the runner, the runner's tests, the commit hook, its own settings, its instructions or this README. | `runner/settings.json` |
| Hidden credentials | The session's commands cannot read my secrets file, my SSH keys or the Claude token. | `runner/settings.json` |
| The worked-examples gate | `scripts/submit` sends nothing until that part's tests pass. It refuses an answer the site has already judged, and it stops after five wrong answers to a part. | `aoc/submit.py` |
| The commit check | A commit is refused unless format, lint, types and tests pass. Every committed day must also still print the answers the site accepted. | `aoc/check.py`, `scripts/hooks/pre-commit` |
| The launcher pushes | The session has no route to GitHub. The launcher pushes the day's commit after the session has exited. It refuses a commit that touches anything but a day's solution, its tests and `RESULTS.md`, or that holds my session cookie. | `aoc/launcher.py` |
| Time boxes and a spend cap | A first attempt is stopped after 60 minutes and a second after 120. The launcher caps one session's estimated spend at $25. | `aoc/launcher.py` |

The procedure the session follows is [`.claude/skills/solve-day/SKILL.md`](.claude/skills/solve-day/SKILL.md), and the code standard it tidies to is in [`CLAUDE.md`](CLAUDE.md).

## What went wrong

Two things went wrong during the 2026 event.

- **A slow machine on day 4.** Ten minutes before the unlock, `claude --version` took longer than 30 seconds to answer and most of the model checks got no reply. The session ran on the fallback model and took 14 minutes over the two stars. The commit check never finished in either attempt, so the day was left uncommitted. I committed it three days later, when the same check passed. I have not found what slowed the machine.
- **A part with no worked example on day 7.** Part two's text gave no example to test against, and the skill did not send an answer for a part like that. The session had its answer about four minutes after the unlock and left it in its note. I had it sent nine hours later and it was right. The skill now sends an answer like that once a second, independent method gives the same result on the real input.

Everything else happened in rehearsal on past puzzles or while building the runner.

- **A consent prompt nobody could answer.** My Claude Code configuration folder links to an external disk. Under launchd, macOS asked for consent to reach that disk and the prompt waited on an empty screen, so every session hung at startup. Twice a rehearsal stopped before a solve began. Sessions now save no transcript, and a session that runs on a token gets a configuration folder on the internal disk.
- **A deny rule that blocked the session's own commit.** A rule denying edits under `.git/` also applied inside the sandbox, so `git add` could not write the index. Three practice days were solved and left uncommitted. The rule now covers only `.git/config` and `.git/hooks`.
- **A setting that changed the permission mode.** `CLAUDE_CODE_SUBPROCESS_ENV_SCRUB=1` hid the token from the session's commands. It also forced the permission mode back to the default, so every command that does work was refused. Two sessions ended with nothing sent. `sandbox.credentials` hides the token now.
- **Command forms the sandbox refuses.** A multi-line `python -c`, a shell loop, `sed -i` and a heredoc were each denied. Every session found another way and lost no star. The skill now names those forms, so a session does not try them.
- **The last day of an event.** Its second star has no puzzle. The first session to reach that day left it uncommitted. The skill now treats the day as finished after part one.
- **Tests that reached the real repository.** Inside a linked worktree, git gives a commit hook the repository's absolute path. The runner's tests start git in temporary folders, and under the hook they rewrote the real repository's settings instead. Nothing was pushed. Every test now drops git's hook variables first, in `tests/runner/conftest.py`.

## Requests to adventofcode.com

The r/adventofcode wiki has [guidelines for automated tools](https://www.reddit.com/r/adventofcode/wiki/faqs/automation). This is what the code does on each point.

- **Inputs are downloaded once.** `fetch` in `aoc/fetch.py` requests a day's input only when `.cache/` does not hold it.
- **Nothing is requested before the unlock.** `wait_for_unlock` in `aoc/fetch.py` holds the first request until two seconds after it.
- **A day is six requests when nothing is retried.** The puzzle page is read twice, the input once, two answers are sent and the board is read once.
- **Retries are spaced.** While a page answers 404 or a server error, `get_once_unlocked` in `aoc/fetch.py` asks again every 5 seconds for up to 5 minutes.
- **Answers wait.** `aoc/submit.py` waits out any delay the site states before it sends another answer.
- **The private board is read at most once every 15 minutes.** `read_board` in `aoc/board.py` refuses an earlier read.
- **Every request names this repository.** The User-Agent is `github.com/gwhthompson/advent-of-code`, set in `aoc/site.py`. To reach me about these requests, open an issue here.
- **No puzzle text, example or input is committed.** They live in `.cache/`, which `.gitignore` keeps out, and the tests load examples from there through `aoc/data.py`.

## Layout

- `aoc/` is the runner. It fetches the puzzle and input, submits answers, checks commits and starts each day's session.
- `scripts/` holds the commands the session and the scheduled job call.
- `runner/settings.json` holds the session's sandbox and permissions.
- `solutions/` holds one module per day, and `tests/` holds each day's worked examples and the runner's own tests.

<details>
<summary>Run it yourself</summary>

You need macOS, [uv](https://docs.astral.sh/uv/) and [Claude Code](https://code.claude.com/docs/en/setup). Clone to `~/advent-of-code`, because the write locks in `runner/settings.json` name that folder.

```sh
git clone https://github.com/gwhthompson/advent-of-code.git ~/advent-of-code
cd ~/advent-of-code
uv sync
git config core.hooksPath scripts/hooks
```

To use the scripts by hand, export your own session cookie first.

```sh
export AOC_SESSION=...
scripts/fetch 2026 1
scripts/submit 2026 1 1 -- ANSWER
```

`scripts/fetch` prints where it saved the puzzle and how many parts are visible. `scripts/submit` prints the site's verdict.

To run a day unattended, put `AOC_SESSION` in `~/.env`, and `AOC_BOARD_ID` as well if you want a private board read.

```sh
scripts/run-day 2026 1
```

With a year and a day, `scripts/run-day` solves that past day. With no arguments it solves the puzzle that unlocks today. `launchd/advent-of-code.example.plist` is the schedule: replace `YOU` with your user name before you load it.

The session runs on the machine's Claude Code login. If `~/.config/advent-of-code/claude-credentials` exists, the launcher asks it for a token first. Mine is a local command that is not published.

`scripts/check` reads each committed day's examples from `.cache/`, so it fails on my days in a fresh clone. `.venv/bin/python -m pytest tests/runner` runs anywhere.

</details>

## Licence

[MIT](LICENSE).
