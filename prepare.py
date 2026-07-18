"""
prepare.py — FIXED evaluation harness for wordle-autoresearch.

THIS FILE IS READ-ONLY FOR THE AGENT. It is the ground-truth metric.

Responsibilities:
  - One-time data prep: downloads the allowed-guess list, the original
    curated answer pool, and the historical NYT answers archive if missing.
  - Chronological DEV / VAL / TEST splits of the historical answers.
  - The Wordle feedback function (single source of truth, correct
    duplicate-letter handling).
  - evaluate(): simulates the Solver from solver.py over a split and prints
    a greppable summary. Default split is VAL (the ratchet metric).
    TEST is run by the HUMAN ONLY via `--test` at the end of the project.

Usage:
  uv run prepare.py            # evaluate solver.py on VAL  (the loop metric)
  uv run prepare.py --info     # show data/split info, run no games
  uv run prepare.py --test     # HUMAN ONLY: final evaluation on TEST
"""

import json
import random
import sys
import time
import urllib.request
from collections import Counter
from datetime import date, timedelta
from pathlib import Path

# ----------------------------------------------------------------------------
# Fixed constants
# ----------------------------------------------------------------------------

DATA_DIR = Path(__file__).parent / "data"
HISTORY_JSON = DATA_DIR / "wordle_solutions.json"  # auto-downloaded if missing
ALLOWED_TXT = DATA_DIR / "allowed_guesses.txt"     # auto-downloaded if missing
POOL_TXT = DATA_DIR / "answers_pool.txt"           # auto-downloaded if missing

ALLOWED_URL = "https://raw.githubusercontent.com/tabatkins/wordle-list/main/words"
POOL_URL = "https://raw.githubusercontent.com/Kinkelin/WordleCompetition/main/data/official/shuffled_real_wordles.txt"
WORDLE_ARCHIVE_URL = (
    "https://raw.githubusercontent.com/Hamster45105/wordle-archive/main/"
    "solutions/wordle_solutions.json"
)

DEV_FRAC = 0.70    # oldest 70% of history: fully visible to the solver
VAL_FRAC = 0.20    # next 20%: the ratchet metric (agent sees score only)
                   # remaining ~10% (most recent): TEST, human-only

MAX_GUESSES = 6
FAIL_GUESSES = 7       # a failed game counts as 7 guesses in the mean
FAIL_PENALTY = 10.0    # score = mean_guesses + FAIL_PENALTY * fail_rate
EVAL_BUDGET_S = 60.0   # wall-clock budget for the WHOLE evaluation
TIMEOUT_SCORE = 999.0  # reported score when the budget is exceeded
RNG_SEED = 1337        # determinism for any use of `random` by the solver

# ----------------------------------------------------------------------------
# Data prep
# ----------------------------------------------------------------------------


def _download(url: str, dest: Path) -> None:
    print(f"downloading {url} -> {dest}", file=sys.stderr)
    with urllib.request.urlopen(url, timeout=30) as r:
        text = r.read().decode("utf-8")
    words = []
    for line in text.replace(",", "\n").split("\n"):
        w = line.strip().strip('"').strip().lower()
        if len(w) == 5 and w.isalpha():
            words.append(w)
    dest.write_text("\n".join(sorted(set(words))) + "\n")


def _download_json(url: str, dest: Path) -> None:
    print(f"downloading {url} -> {dest}", file=sys.stderr)
    with urllib.request.urlopen(url, timeout=30) as r:
        dest.write_bytes(r.read())


def load_word_list(path: Path, url: str) -> list[str]:
    if not path.exists():
        DATA_DIR.mkdir(parents=True, exist_ok=True)
        _download(url, path)
    words = [w.strip().lower() for w in path.read_text().splitlines()]
    words = [w for w in words if len(w) == 5 and w.isalpha()]
    return sorted(set(words))


def load_history(path: Path) -> list[tuple[str, str]]:
    """Return [(date_str, word)] sorted ascending by date.

    Fetched once from WORDLE_ARCHIVE_URL and cached at `path` so the
    DEV/VAL/TEST splits stay fixed for the life of the experiment (the
    upstream archive is appended to daily). Rows are capped at yesterday's
    date: the archive includes NYT's not-yet-published lookahead answers,
    which must be excluded from "historical" data.
    """
    if not path.exists():
        DATA_DIR.mkdir(parents=True, exist_ok=True)
        _download_json(WORDLE_ARCHIVE_URL, path)

    cutoff = (date.today() - timedelta(days=1)).isoformat()
    data = json.loads(path.read_text())
    rows = []
    for date_str, word in data.items():
        word = word.strip().lower()
        if not (len(date_str) == 10 and date_str[4] == "-" and date_str[7] == "-"):
            continue
        if date_str > cutoff:
            continue
        if not (len(word) == 5 and word.isalpha()):
            continue
        rows.append((date_str, word))
    if len(rows) < 50:
        sys.exit(f"ERROR: only parsed {len(rows)} usable rows from {path}.")
    rows.sort(key=lambda r: r[0])
    # de-duplicate exact (date, word) repeats
    seen, out = set(), []
    for r in rows:
        if r not in seen:
            seen.add(r)
            out.append(r)
    return out


def make_splits(history: list[tuple[str, str]]):
    n = len(history)
    i_dev = round(n * DEV_FRAC)
    i_val = round(n * (DEV_FRAC + VAL_FRAC))
    return history[:i_dev], history[i_dev:i_val], history[i_val:]


# ----------------------------------------------------------------------------
# Wordle mechanics (single source of truth)
# ----------------------------------------------------------------------------


def feedback(guess: str, answer: str) -> str:
    """Return 5-char feedback: G=green, Y=yellow, B=grey.

    Correct duplicate handling: greens are consumed first; remaining answer
    letters satisfy yellows left-to-right; surplus repeats are grey.
    """
    fb = ["B"] * 5
    remaining = Counter()
    for i in range(5):
        if guess[i] == answer[i]:
            fb[i] = "G"
        else:
            remaining[answer[i]] += 1
    for i in range(5):
        if fb[i] == "B" and remaining[guess[i]] > 0:
            fb[i] = "Y"
            remaining[guess[i]] -= 1
    return "".join(fb)


# ----------------------------------------------------------------------------
# Evaluation
# ----------------------------------------------------------------------------


def evaluate(answers: list[str], dev_answers: list[str], allowed: list[str],
             pool: list[str]) -> dict:
    from solver import Solver  # imported lazily; the agent-edited file

    allowed_set = set(allowed)
    random.seed(RNG_SEED)
    solver = Solver(dev_answers=list(dev_answers), allowed=list(allowed),
                    pool=list(pool))

    t0 = time.monotonic()
    guesses_per_game, fails, dist = [], 0, Counter()
    timed_out = False

    for answer in answers:
        if time.monotonic() - t0 > EVAL_BUDGET_S:
            timed_out = True
            break
        solver.new_game()
        history: list[tuple[str, str]] = []
        used = None
        for turn in range(1, MAX_GUESSES + 1):
            g = solver.guess(list(history))
            if not (isinstance(g, str) and len(g) == 5 and g.isalpha()):
                raise ValueError(f"solver returned invalid guess: {g!r}")
            g = g.lower()
            if g not in allowed_set:
                raise ValueError(f"illegal guess not in allowed list: {g!r}")
            if g == answer:
                used = turn
                break
            history.append((g, feedback(g, answer)))
        if used is None:
            fails += 1
            guesses_per_game.append(FAIL_GUESSES)
            dist["X"] += 1
        else:
            guesses_per_game.append(used)
            dist[str(used)] += 1

    elapsed = time.monotonic() - t0
    n = len(guesses_per_game)
    if timed_out or n == 0:
        return {"score": TIMEOUT_SCORE, "mean_guesses": TIMEOUT_SCORE,
                "fail_rate": 1.0, "n_games": n, "elapsed_s": elapsed,
                "dist": dist, "timed_out": True}
    mean_guesses = sum(guesses_per_game) / n
    fail_rate = fails / n
    return {"score": mean_guesses + FAIL_PENALTY * fail_rate,
            "mean_guesses": mean_guesses, "fail_rate": fail_rate,
            "n_games": n, "elapsed_s": elapsed, "dist": dist,
            "timed_out": False}


def print_summary(tag: str, r: dict) -> None:
    print("---")
    print(f"split:         {tag}")
    print(f"score:         {r['score']:.4f}")
    print(f"mean_guesses:  {r['mean_guesses']:.4f}")
    print(f"fail_rate:     {r['fail_rate']:.4f}")
    print(f"n_games:       {r['n_games']}")
    print(f"elapsed_s:     {r['elapsed_s']:.1f}")
    if r["timed_out"]:
        print(f"TIMED OUT: exceeded {EVAL_BUDGET_S:.0f}s budget; "
              f"score set to {TIMEOUT_SCORE}")
    hist = " ".join(f"{k}:{r['dist'][k]}"
                    for k in ["1", "2", "3", "4", "5", "6", "X"])
    print(f"guess_dist:    {hist}")


# ----------------------------------------------------------------------------
# Main
# ----------------------------------------------------------------------------


def main() -> None:
    allowed = load_word_list(ALLOWED_TXT, ALLOWED_URL)
    pool = load_word_list(POOL_TXT, POOL_URL)
    history = load_history(HISTORY_JSON)
    dev, val, test = make_splits(history)

    if "--info" in sys.argv:
        print(f"history rows:  {len(history)}"
              f"  ({history[0][0]} .. {history[-1][0]})")
        print(f"DEV:  {len(dev)} answers  ({dev[0][0]} .. {dev[-1][0]})")
        print(f"VAL:  {len(val)} answers  ({val[0][0]} .. {val[-1][0]})")
        print(f"TEST: {len(test)} answers ({test[0][0]} .. {test[-1][0]})"
              "  [HUMAN-ONLY]")
        print(f"allowed guesses: {len(allowed)}   answer pool: {len(pool)}")
        return

    dev_answers = [w for _, w in dev]
    if "--test" in sys.argv:
        # HUMAN ONLY. The agent must never run this.
        r = evaluate([w for _, w in test], dev_answers, allowed, pool)
        print_summary("TEST", r)
    else:
        r = evaluate([w for _, w in val], dev_answers, allowed, pool)
        print_summary("VAL", r)


if __name__ == "__main__":
    main()
