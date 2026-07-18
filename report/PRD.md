# PRD — "Teaching an AI to Beat Wordle" Interactive Report

## 1. Purpose

A single-page, visually impressive HTML report presenting the
wordle-autoresearch project: an autonomous AI agent that iteratively
discovered a Wordle-solving strategy tuned to the real NYT editorial answer
distribution. The page is a **portfolio piece** — it must impress within the
first screenful, then reward deeper reading with rigorous methodology and
honest analysis.

## 2. Audience

- Primary: recruiters and hiring managers skimming a GitHub portfolio
  (non-specialists — need the story and the headline result fast).
- Secondary: technical peers / data scientists who will scrutinize the
  methodology (need the splits, the metric, the leakage controls, the
  benchmark context).

The page must serve both: plain-English narrative first, technical depth
available without obstructing the story.

## 3. Hosting & distribution

- Hosted from the user's GitHub account via **GitHub Pages**.
- Deliverable: a **single self-contained `index.html`** (inline CSS/JS/SVG,
  zero CDN dependencies, no build step, no external fonts required to
  render correctly). Works offline and when cloned.
- Lives in the project repo (proposed: `docs/` folder on the default branch,
  the standard GitHub Pages source) so the report and the code it describes
  ship together. Repo README links to the live page.

## 4. Goals / Non-goals

**Goals**
- Communicate the autoresearch concept (agent loop: hypothesize → edit
  solver → evaluate → keep/discard) in plain English.
- Walk through all 17 experiments as a narrative with results.
- Present the final solver's strategy visually (flow, not code).
- Situate the final score against published benchmarks (theoretical
  optimum, entropy solvers, ML/RL attempts).
- Be honest about limitations (repeated evaluation against one VAL split,
  held-out TEST discipline). Credibility is part of the portfolio value.

**Non-goals**
- Not a live/interactive Wordle solver (possible future add-on).
- Not a paper; no exhaustive math derivations.
- No analytics, tracking, or server-side anything.

## 5. Page structure (top to bottom)

1. **Hero** — Title, one-sentence pitch, and the headline stat presented
   large ("3.80 → 3.50 average guesses" or TEST-split equivalent).
   Animated Wordle-tile motif (letters flipping to green) as the visual
   hook. Scroll cue.
2. **The idea in 30 seconds** — Three-card summary: What (autonomous AI
   research loop), How (evolve a solver, score on hidden answers),
   Result (headline score + benchmark position).
3. **Background** — Wordle rules in one breath (tile graphic, not prose);
   what makes the *real* NYT distribution exploitable (editorial curation,
   no-repeat history, off-list answers). Karpathy autoresearch pattern
   credit and link.
4. **Methodology** — Visual timeline of the chronological DEV / VAL / TEST
   split (1,298 / 371 / 186 answers with date ranges); the metric
   (`score = mean guesses + 10 × fail rate`) explained in words; the rules
   the agent operated under (read-only harness, no peeking, suspicious-jump
   rule, simplicity criterion).
5. **The experiment log** — The centerpiece. Interactive step chart of
   score vs. experiment number (17 points, kept = green / discarded = grey,
   ratchet line showing best-so-far). Hover/tap a point → card with that
   experiment's idea, result, and why it was kept or discarded. Below the
   chart, the same content as an accessible scrollable list (works without
   JS/hover, doubles as mobile fallback).
6. **What the final solver does** — Step-by-step flow diagram
   (filter candidates → drop already-used words → score by positional
   letter frequency + editorial prior → guess). Each step annotated with
   the score improvement it contributed.
7. **Guess distribution** — Before/after histogram (baseline vs. final
   solver: distribution of games solved in 1–6 guesses + failures).
8. **How good is 3.50 really?** — Benchmark bar chart: theoretical optimum
   3.4212 · this project 3.4987 · Q-learning 3.77 · deep RL ~3.9 ·
   actor-critic 4.85+. Framing note that this project's setting (drifting
   editorial distribution, off-list answers) differs from the fixed
   2,315-word academic setting. Sourced links.
9. **Honest limitations** — Repeated evaluation on one VAL split; plateau
   evidence; what the held-out TEST split is for; final TEST result
   (included if run before publication, else marked pending).
10. **Footer** — Author name + links (GitHub, LinkedIn), repo link,
    stack note ("hand-built single-file page, no frameworks"), credits
    (Karpathy's autoresearch, wordle-archive data source, benchmark
    sources).

## 6. Visual design

- **Theme**: Wordle's design language is the identity of the page — tile
  green `#6aaa64`, yellow `#c9b458`, grey `#787c7e`, dark background
  default (portfolio-dramatic), with a light theme via
  `prefers-color-scheme` + manual toggle.
- **Typography**: system font stack; large numerals for stats; generous
  whitespace; max-width prose column (~68ch) with full-bleed charts.
- **Motifs**: 5-tile Wordle rows used as section dividers/headers (e.g.
  section titles spelled in tiles). Hero tiles animate with the
  characteristic flip.
- **Charts**: hand-drawn inline SVG (no chart library), styled to match
  the tile palette, with hover tooltips, direct labels (no legend-hunting),
  and reduced-motion respect. The `dataviz` skill will be loaded at build
  time to calibrate chart design.
- **Animation**: scroll-triggered reveals and tile flips — subtle, fast,
  and fully disabled under `prefers-reduced-motion`.
- **Responsive**: flawless from 375px up; charts scroll or reflow, never
  overflow the page.

## 7. Content sources (all already in-repo or cited)

- `results.tsv` — all 17 experiments (scores, status, descriptions).
- Git history on `autoresearch/jul18` — kept-commit sequence.
- `solver.py` / `prepare.py` — final strategy and evaluation rules.
- Benchmark figures + sources gathered in-session (poirrier.ca,
  tomjohnston.co.uk, W&B RL report, arXiv POMDP paper, IEEE actor-critic).
- Baseline guess distribution: from first run log (may need one re-run of
  the baseline commit to recapture `guess_dist` if not retained).

## 8. Accessibility & quality bar

- Semantic HTML, real text (no text-in-SVG-images), alt/aria labels on all
  charts, keyboard-reachable interactions, WCAG AA contrast in both themes.
- Page weight target < 300 KB (single file, no images beyond inline SVG).
- Renders correctly with JS disabled (charts static, list fallback for
  interactions).

## 9. Success criteria

- A non-technical reader can state what the project did and why it's
  impressive after 30 seconds of scrolling.
- A technical reader can reconstruct the methodology and verify no
  leakage from the page alone.
- Lighthouse: 95+ accessibility/best-practices; no console errors;
  works from `file://` and GitHub Pages.

## 10. Open questions (user decisions before build)

1. **Run TEST first?** Should the human-only `--test` evaluation be run
   *before* building, so the report's headline is the true held-out TEST
   number rather than VAL? (Recommended: yes — stronger portfolio claim;
   it also formally ends the experiment loop.)
2. **Hosting shape**: `docs/` folder in this repo (recommended) vs.
   separate portfolio repo?
3. **Branding**: name/handle/links to show in hero & footer?
4. **Title**: working title "Teaching an AI to Beat Wordle" — keep or
   propose alternatives at build time?
