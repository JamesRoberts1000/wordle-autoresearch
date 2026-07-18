"""
solver.py — the ONE file the agent edits.

Strategy:
  - Candidate universe = curated answer pool UNION historical DEV answers.
  - Each turn, keep only candidates consistent with all feedback so far.
  - If no candidate survives (answer outside the universe), fall back to
    consistent words from the full allowed-guess list.
  - Guess the candidate scoring highest under a positional letter-frequency
    heuristic: for each position, how common is this letter at this
    position among the remaining candidates.
  - Real NYT answers never repeat, so words already seen in dev_answers are
    deprioritized (not hard-excluded) among the scored candidates.

Contract with prepare.py (do not change the interface):
  Solver(dev_answers, allowed, pool)   # lists of lowercase 5-letter words
  .new_game()                          # called once per puzzle
  .guess(history) -> str               # history: [(guess, "GYBBG"), ...]
Guesses must come from the allowed list. `prepare.feedback` is the
ground-truth feedback function and may be imported (never reimplemented).
"""

from collections import Counter

from prepare import feedback


class Solver:
    def __init__(self, dev_answers: list[str], allowed: list[str],
                 pool: list[str]):
        self.allowed = list(allowed)
        self.universe = sorted(set(pool) | set(dev_answers))
        self.used = set(dev_answers)

    def new_game(self) -> None:
        pass  # baseline keeps no per-game state; history is re-filtered

    def _consistent(self, words: list[str],
                    history: list[tuple[str, str]]) -> list[str]:
        out = words
        for g, fb in history:
            out = [w for w in out if feedback(g, w) == fb]
        return out

    def guess(self, history: list[tuple[str, str]]) -> str:
        cands = self._consistent(self.universe, history)
        if not cands:
            cands = self._consistent(self.allowed, history)
        if not cands:  # should not happen; guess anything legal
            return self.allowed[0]
        pos_counts = [Counter(w[i] for w in cands) for i in range(5)]

        def score(w: str) -> int:
            return sum(pos_counts[i][w[i]] for i in range(5))

        unused = [w for w in cands if w not in self.used]
        pick_from = unused if unused else cands
        return max(pick_from, key=lambda w: (score(w), w))
