# HANDOFF — resume point for boris_YC / unhobble-the-overhang

**Read this first each new session.** There is no `CLAUDE.md` in this repo; the only
standing conventions are the ones in the "How to work" section at the bottom.

## Current state (as of 2026-07-28, remote `01580b0`)

Everything is committed and pushed to `main` on
`github.com/az9713/unhobble-the-overhang`. Local and remote both at `01580b0`, verified
with `git ls-remote` rather than a clean exit code. Nothing is waiting on anyone.

**Pushing this repo trips GitHub push protection.** `visual/pages/01-overflow/good.html:19`
contains a synthetic `sk_live_...` string — it is the *fault fixture* for the overflow page, the
long unbreakable token that is supposed to overflow its card, and its tail is keyboard rows. Both
alerts (Stripe, Highnote) were allowlisted as test usage on 2026-07-28, so pushes go through now.
**Never rewrite history to silence it.** The commit-ordering proof — reference PNGs at `2561062`,
repair agent at `bec0619`, three minutes later — is this experiment's central evidence, and those
hashes are cited in five documents. A rewritten history is exactly what that guarantee exists to
rule out.

**Task 1 — the HTML page. DONE and live.**
- `claude_product_overhang_matrix.html`, `README.md`, `screenshot.png`.
- Live at https://az9713.github.io/unhobble-the-overhang/claude_product_overhang_matrix.html
  (GitHub Pages on `main`, verified HTTP 200). README embeds the screenshot as a clickable
  link to it. Repo About box has a description and the homepage link set.

**Task 2 — "unhobble one of the overhangs". DONE and published.**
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

Working tree is clean apart from deliberately-untracked local source material:
`.ignore/` (holds `cc1_boris.txt`, `cc2_boris.txt`, `cc3_boris.txt`, `cc5_boris.txt`),
`summary-06-boris-cherny-claude-code-yc.md`, and `transcript.txt`. These were never part of
what this repo publishes. **Leave them untracked; never `git add -A` here** — doing so once
swept all of them in and needed an amend to undo.

**Task 3 — visual regression repair. BUILT, RUN, REVIEWED, AND PUSHED.**
Lives in `visual/`. Read `visual/CONTEXT.md` rather than re-deriving — it is the full
self-contained account (objective, implementation, results, how to read them, open issues).
One-line summary: 10 of 10
seeded CSS faults repaired and both controls left untouched — then adversarial review found the
run was not the blind test it claimed to be, because every agent's working directory was named
after its own fault. The repairs are real; the blindness was not. Full findings and the nine
failed attacks are in `visual/ORACLE.md` addendum 3.

## Next task

**Run H2f — the blind re-run.** Pre-registered in `visual/HYPOTHESES.md` with its prediction
already committed: **9–10 of 10, both controls PRESERVED. Below 8 means the leak was
load-bearing** and the published 10/10 was measuring the hint rather than the capability.

The harness is already fixed for it — `repair.py prepare` now uses opaque SHA-256 directory names
and ships only `oracle.py` (which names no fault, control or page) instead of the whole of
`vis.py`. So the run is mechanical:

```
cd visual
python vis.py check && python repair.py check && python mutate.py   # all must pass
python repair.py prepare          # 12 opaque work dirs; map in workdirs.json
#   dispatch one repair agent per directory, same prompt as before,
#   giving ONLY the directory path — never the page id
python repair.py score            # verdicts and scoreboard
```

Costs 12 subagents. **Ask before spending them.** Do not peek at `workdirs.json` when writing the
agent prompts; the whole point is that the prompt cannot carry the page identity.

Two smaller open items, both pre-registered, neither started: **H2e** (a positive control that
bounds τ at ~11 px instead of certifying it at 149× τ) and **H2b** (withhold the source entirely,
predicted 3–5 of 10 — the only test that actually addresses the hypothesis as worded).

*Why this one.* The research project's real lesson was that a harness works because of its
*oracle* — a cheap automatic check telling the model whether it just made things better or
worse. For UI work that oracle is a screenshot diff, and it already exists. The loop closes
locally: change CSS → re-render → the diff shrinks or it doesn't → try again. Chrome is
already wired up through the browser tools, so no network fetch per iteration (contrast the
research loop, which cost a fetch plus a ~30s bootstrap).

*Why it's a real overhang.* Percy, Chromatic and BackstopJS all *detect* visual regressions,
then stop and hand a human a red diff. Detection is solved; repair is not. That is exactly
the hobble shape from the talk — the tool can only report, while the model underneath could
read the diff, find the offending rule and fix it.

*Why not the alternatives.* Matrix #1 (enterprise back-office) ranks higher commercially but
needs ERP access this machine doesn't have, so it isn't buildable here. Continuing the
trading work is worse: `research/HYPOTHESES.md` node H1b already established the power
ceiling is **structural** — daily index data cannot resolve a 5–10 bps/day effect in a
16-year window (~61 years needed). Another pass on the same data yields another null by
arithmetic, not by discovery. Settling it properly needs intraday data or a lower-variance
estimator — a genuinely new pre-registration, not an extension of the existing one.

*Shape.* ~10 pages with seeded CSS faults (overflow, z-index, flex collapse, contrast
failure); reference PNGs **committed before the repair agent exists**; a pixel-diff scorer; a
repair loop capped at N attempts; a scoreboard reporting fixed / unchanged / made-worse.

*The pre-registration discipline carries over, renamed.* Commit the broken page and its
correct reference screenshot before the repair agent runs, so nobody can claim the target was
retrofitted to whatever the model produced. And carry over the mutation habit: hand the agent
a page that is **already correct** and confirm it changes nothing. A repair harness that
always finds something to fix is decorative in exactly the way those three assertions were.

*Known risk to handle up front.* Pixel diffs are noisy across font rendering and
antialiasing. Calibrate the scorer's tolerance threshold on unmodified pages **before** any
repair runs, or the noise floor gets reported as success.

If the user asks for something else, that takes precedence.

## Where to read things (reference, don't re-derive)

- `visual/CONTEXT.md` — **start here for task 3.** Self-contained: the overhang and why it was
  picked, every pre-registered threshold, the measured results, how to interpret them, what
  review took back, and all four open hypotheses with their committed predictions.
- `visual/README.md` — task 3: what was built, what it found, and what review took back.
- `visual/ORACLE.md` — pre-registration plus three addenda. Addendum 3 is the full review:
  eleven findings **and nine failed attacks**. Keep the failures if you rewrite anything.
- `visual/HYPOTHESES.md` — H2 with its amended verdict, plus H2b/H2c/H2e/H2f open with
  predictions already committed.
- `research/README.md` — task 2: what was built and what it found.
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
