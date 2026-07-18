# wordle-autoresearch

An adaptation of Andrej Karpathy's [autoresearch](https://github.com/karpathy/autoresearch)
pattern to Wordle: an AI agent autonomously iterates on a solver, scored against a
hidden validation slice of real historical NYT answers.

Three files matter:

- **`prepare.py`** — fixed data prep, chronological DEV/VAL/TEST splits, the
  feedback function, and the evaluation metric. **Not modified.**
- **`solver.py`** — the single file the agent edits. The Wordle strategy.
- **`program.md`** — instructions for the agent. Edited by the human.

Metric: `score = mean_guesses + 10 × fail_rate` on the VAL split (lower is
better). Final strategies are judged once, by the human, on the held-out TEST
split (most recent answers): `python prepare.py --test`.

## Quick start

```bash
# 1. Verify setup (auto-downloads word lists and the historical NYT
#    answers archive on first run)
uv run prepare.py --info   # or: python3 prepare.py --info

# 2. Run one manual evaluation of the baseline solver
uv run prepare.py

# 3. Go autonomous: open Claude Code in this repo and prompt:
#    "Have a look at program.md and let's kick off a new experiment!
#     Let's do the setup first."
```

No dependencies beyond the Python standard library. No GPU.
