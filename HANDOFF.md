# HANDOFF — resume point for boris_YC / unhobble-the-overhang

**Read this first each new session.** There is no `CLAUDE.md` in this repo; the only
standing conventions are the ones in the "How to work" section at the bottom.

## ⚠ Decision waiting on the user — do not act on it unilaterally

**15 local commits are unpushed** (`dc3d602`…`7524c9f`), and pushing them is the user's
call, not a default. The original instruction for this repo was *"commit and push the
`*.html` only"*, so everything in `research/` was deliberately kept local. `HANDOFF.md`
itself is committed locally for the same reason — pushing it would carry all 15 with it.

```
local  7524c9f      remote origin/main  05ab281      15 commits ahead
```

Ask before pushing. If the user says go: `git push` sends all 15 at once.

## Current state

**Task 1 — the HTML page. DONE and live, pushed.**
- `github.com/az9713/unhobble-the-overhang` — `claude_product_overhang_matrix.html`,
  `README.md`, `screenshot.png`, all at remote `05ab281`.
- Live at https://az9713.github.io/unhobble-the-overhang/claude_product_overhang_matrix.html
  (GitHub Pages on `main`, verified HTTP 200). README embeds the screenshot as a clickable
  link to it. Repo About box has a description and the homepage link set.

**Task 2 — "unhobble one of the overhangs". DONE, local only.**
Picked overhang #2 from the matrix, *Claude Code for scientific research*, and built a
working research harness in `research/`. Full detail lives in `research/README.md` — read
that rather than re-deriving. One-line summary: pre-registered a falsifiable hypothesis
before downloading any data, ran it, and it came back **KILLED**, with the useful result
being a *bound* (no effect above ~9.6 bps/day) rather than the null itself.

Two adversarial review passes by a subagent found nine real problems, all fixed:
- Pass 1 (six findings, `1a88bff`): one published claim of mine was **backwards** — adjusted
  close is a total-return series, so it biases the result *against* the hypothesis by
  0.87 bps/day. Plus a live off-by-one, and two of four verdict cells being unreachable.
- Pass 2 (three findings, `070f59d`): the analysis was correct but the *guards* were not —
  all three self-check assertions passed on deliberately broken code, and two of my own
  documents contradicted each other with the flattering version in the wrong file.

Working tree clean apart from four deliberately-untracked source files: `cc1_boris.txt`,
`cc2_boris.txt`, `summary-06-boris-cherny-claude-code-yc.md`, `transcript.txt`.

## Next task

**There is no outstanding work.** Both tasks are complete and the review is closed with
nothing pending on either side. The only open item is the push decision above.

If the user wants to continue rather than start something new, the honest next steps are:
- **Push and link.** Push the 15 commits, then add a line to the top-level `README.md`
  pointing at `research/` as a worked example of unhobbling the overhang.
- **A second overhang.** The matrix ranks five Tier-1 candidates; #1 (enterprise back-office
  operations) ranks higher commercially but needs ERP access this machine doesn't have.
  Runner-up that *is* buildable locally: visual regression / UI repair.
- **Settle the TOM question properly.** `research/HYPOTHESES.md` node H1b establishes the
  power ceiling is structural — daily index data cannot resolve a 5–10 bps/day effect in a
  16-year window. A design that could would need intraday data or a lower-variance
  estimator, not more correlated markets. That is a genuinely new pre-registration, not an
  extension of the existing one.

If the user asks for something else, that takes precedence.

## Where to read things (reference, don't re-derive)

- `research/README.md` — what was built and what it found. **Start here.**
- `research/ORACLE.md` — the pre-registration, plus addendum 2, which is the full list of
  every review finding *and* the seven attacks that failed. The failed attacks matter as
  much as the hits; don't drop them if you rewrite anything.
- `research/HYPOTHESES.md` — the hypothesis tree, append-only, with each node's verdict.
- `claude_product_overhang_matrix.html` — the source matrix the overhang was picked from.
- `summary-06-boris-cherny-claude-code-yc.md` (untracked) — notes on the source talk.

## Session-transient scratch (regenerate; durable record is the committed output)

All verification scripts lived in the scratchpad and are **gone after clear**. Each was a
throwaway that confirmed one claim before it was published; the durable record is the
committed number in the docs, not the script. If a claim needs re-checking, the pattern was:
import from `research/run.py`, recompute the single quantity, compare to the published value.

The one worth knowing about is `mutate.py` — it was scratchpad-only at first and is now
**committed** precisely because the README makes a claim about it. That is the general rule
this project settled on: *if a document claims the code guarantees something, the check for
it must be committed and runnable, not a story about something that happened once.*

## How to work (essentials)

- **Verify by observing effects, never from a clean exit.** Every number in `research/` was
  reproduced before being published, including the reviewer's own figures.
- **Run the checks before trusting a change:**
  ```
  cd research
  python run.py check        # self-check, synthetic data, no network
  python mutate.py           # breaks the code on purpose; exit 1 if a guard is decorative
  python run.py              # H1  (~30s, bootstrap)
  python pooling.py          # H1b
  ```
  `mutate.py` is the important one. Three guards here once passed on broken code, including
  the assertion written specifically to catch the bug it missed.
- **Don't edit the pre-registration's protocol after seeing results.** Corrections go in a
  dated addendum that says plainly whether it was written before or after the verdict.
  `ORACLE.md` addendum 1 was pre-data (provable by commit timestamps: committed 06:36:36,
  data downloaded 06:36:53); addendum 2 was post-result and says so.
- **Commit discipline:** this user's convention is commit freely, **push only when asked.**
