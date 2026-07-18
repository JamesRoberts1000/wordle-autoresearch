"""
solver.py — the ONE file the agent edits.

Baseline strategy (deliberately simple, plenty of headroom):
  - Candidate universe = curated answer pool UNION historical DEV answers.
  - Each turn, keep only candidates consistent with all feedback so far.
  - If no candidate survives (answer outside the universe), fall back to
    consistent words from the full allowed-guess list.
  - Guess the candidate whose set of unique letters is most frequent among
    the remaining candidates (greedy letter-frequency heuristic).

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
        counts = Counter(ch for w in cands for ch in set(w))
        return max(cands, key=lambda w: (sum(counts[c] for c in set(w)), w))
