# wordle-autoresearch

This is an experiment to have an LLM agent do its own research: autonomously
discover a Wordle-solving strategy tuned to the real (human-curated) NYT
answer distribution, using historical daily answers.

## Setup

To set up a new experiment, work with the user to:

1. **Agree on a run tag**: propose a tag based on today's date (e.g. `jul18`).
   The branch `autoresearch/<tag>` must not already exist — this is a fresh run.
2. **Create the branch**: `git checkout -b autoresearch/<tag>` from current master.
3. **Read the in-scope files**: The repo is small. Read these files for full context:
   - `README.md` — repository context.
   - `prepare.py` — fixed constants, data loading, splits, feedback function,
     evaluation. Do not modify.
   - `solver.py` — the file you modify. The Wordle strategy.
4. **Verify data exists**: run `uv run prepare.py --info`. It should print the
   DEV/VAL/TEST split sizes and date ranges (the historical answers archive
   is auto-downloaded from GitHub on first run and cached at
   `data/wordle_solutions.json`). If it errors, tell the human to check
   network access.
5. **Initialize results.tsv**: Create `results.tsv` with just the header row.
   The baseline will be recorded after the first run.
6. **Confirm and go**: Confirm setup looks good.

Once you get confirmation, kick off the experimentation.

## Experimentation

Each experiment is a full simulation of your solver against the hidden VAL
split of historical answers. You launch it simply as: `uv run prepare.py`.
The whole evaluation has a **fixed 60-second wall-clock budget**; exceeding it
scores 999 (an automatic discard).

**What you CAN do:**
- Modify `solver.py` — this is the only file you edit. Everything is fair
  game: opening word, candidate scoring, entropy vs. frequency heuristics,
  priors fitted on the `dev_answers` list passed to `Solver.__init__`,
  excluding or down-weighting already-used answers, positional letter models,
  precomputed guess tables (built at `__init__` time within reason),
  endgame tie-breaking, etc.
- Keep the `Solver` interface exactly as documented in `solver.py`.
- Import `feedback` from `prepare.py` — it is the ground-truth rule.

**What you CANNOT do:**
- Modify `prepare.py`. It is read-only. It contains the fixed evaluation,
  data loading, splits, and constants. It is the ground truth metric.
- Modify anything in `data/`.
- **Never open, read, cat, grep, or otherwise inspect
  `data/wordle_solutions.json`.** The only permitted access to historical
  answers is the `dev_answers` list handed to your `Solver` at runtime.
  The VAL and TEST rows are strictly off limits; the only signal you may
  use from VAL is the printed score.
- **Never run `uv run prepare.py --test`.** The TEST split is evaluated
  once, by the human, at the very end of the project.
- Never hardcode specific answer words into `solver.py` beyond what your
  code derives from `dev_answers` at runtime.
- Install new packages or add dependencies. Standard library only.

**The goal is simple: get the lowest score on VAL.**
`score = mean_guesses + 10 × fail_rate` (a fail counts as 7 guesses).
Lower is better. For reference, exhaustive-search solvers achieve ~3.42 mean
guesses against the uniform answer pool; beating that on VAL means you are
successfully exploiting the editorial answer distribution.

**Suspicious-jump rule**: any single change that improves VAL score by more
than ~0.3 is suspect. Before keeping it, re-read your own diff and check for
data leakage (peeking at VAL/TEST, degenerate metric gaming). If in doubt,
discard.

**Simplicity criterion**: All else being equal, simpler is better. A tiny
improvement that adds ugly complexity is not worth it. An equal score from
less code is a win — keep it. When evaluating whether to keep a change, weigh
the complexity cost against the improvement magnitude.

**The first run**: Your very first run should always be to establish the
baseline, so you will run the evaluation with `solver.py` as is.

## Output format

Once the script finishes it prints a summary like this:

```
---
split:         VAL
score:         3.8912
mean_guesses:  3.8450
fail_rate:     0.0046
n_games:       432
elapsed_s:     9.8
guess_dist:    1:0 2:31 3:150 4:170 5:60 6:19 X:2
```

You can extract the key metric from the log file:

```
grep "^score:" run.log
```

## Logging results

When an experiment is done, log it to `results.tsv` (tab-separated, NOT
comma-separated — commas break in descriptions).

The TSV has a header row and 5 columns:

```
commit	score	mean_guesses	status	description
```

1. git commit hash (short, 7 chars)
2. score achieved (e.g. 3.8912) — use 999.0000 for crashes/timeouts
3. mean_guesses (e.g. 3.8450) — use 0.0000 for crashes
4. status: `keep`, `discard`, or `crash`
5. short text description of what this experiment tried

Example:

```
commit	score	mean_guesses	status	description
a1b2c3d	3.8912	3.8450	keep	baseline letter-frequency solver
b2c3d4e	3.7104	3.6900	keep	entropy-max guess selection over candidates
c3d4e5f	3.7500	3.7210	discard	positional letter weights only
d4e5f6g	999.0000	0.0000	crash	full 2-ply lookahead (timeout)
```

## The experiment loop

The experiment runs on a dedicated branch (e.g. `autoresearch/jul18`).

LOOP FOREVER:

1. Look at the git state: the current branch/commit we're on
2. Tune `solver.py` with an experimental idea by directly hacking the code.
3. git commit
4. Run the experiment: `uv run prepare.py > run.log 2>&1` (redirect
   everything — do NOT use tee or let output flood your context)
5. Read out the results: `grep "^score:\|^mean_guesses:\|^fail_rate:" run.log`
6. If the grep output is empty, the run crashed. Run `tail -n 50 run.log` to
   read the Python stack trace and attempt a fix. If you can't get things to
   work after more than a few attempts, give up on the idea.
7. Record the results in the tsv (NOTE: do not commit the results.tsv file,
   leave it untracked by git)
8. If score improved (lower), you "advance" the branch, keeping the git commit
9. If score is equal or worse, you git reset back to where you started

The idea is that you are a completely autonomous researcher trying things
out. If they work, keep. If they don't, discard. And you're advancing the
branch so that you can iterate. If you feel like you're getting stuck in some
way, you can rewind but you should probably do this very very sparingly (if
ever).

**Timeout**: A full evaluation takes well under 2 minutes (60s simulation
budget + startup). If a run exceeds 3 minutes, kill it and treat it as a
failure (discard and revert).

**Crashes**: If a run crashes (illegal guess, a bug, or etc.), use your
judgment: If it's something dumb and easy to fix (e.g. a typo, a missing
import), fix it and re-run. If the idea itself is fundamentally broken, just
skip it, log "crash" as the status in the tsv, and move on.

**Ideas to explore** (non-exhaustive; you are expected to go beyond these):
information-gain / entropy maximization; probe words while many candidates
remain vs. answer-guessing when few remain; frequency priors fitted on
dev_answers (letter, positional, or word-level); treating past answers as
unlikely-to-repeat (soft weighting, not a hard filter); precomputed opening
and second-guess tables; smarter tie-breaking among near-equal candidates;
handling answers that fall outside the curated pool.

**NEVER STOP**: Once the experiment loop has begun (after the initial setup),
do NOT pause to ask the human if you should continue. Do NOT ask "should I
keep going?" or "is this a good stopping point?". The human might be asleep,
or gone from a computer and expects you to continue working *indefinitely*
until you are manually stopped. You are autonomous. If you run out of ideas,
think harder — re-read the in-scope files for new angles, try combining
previous near-misses, try more radical strategy changes. The loop runs until
the human interrupts you, period.
