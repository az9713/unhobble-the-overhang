# CONTEXT — unhobbling the visual-repair overhang

**Purpose of this file.** A single self-contained account of what this overhang is, what was
built, what came back, how to read the numbers, and what is still open — written so a future
session with no memory of the work can pick it up without re-deriving anything.

It is a *narrative* companion, not a source of truth. Where this file and the canonical
documents disagree, the canonical documents win:

| File | Authority over |
|---|---|
| `ORACLE.md` | The pre-registration and its three addenda. The scoring rule, τ procedure, verdict tables, permissions, and the full adversarial review (addendum 3). |
| `HYPOTHESES.md` | The hypothesis tree. Every node's prediction-before-the-run and verdict-after. Append-only. |
| `README.md` | The public write-up of the run, with corrections in place. |
| `scoreboard.json`, `damage.json`, `calibration.json`, `attempts.json` | The measured numbers. |

---

## 1. Objective

### The overhang

*Product overhang* is the gap between what the model can already do and what any product lets it
express. *Hobbling* is when the product is the thing in the way. The move — from the Boris Cherny
YC talk this repo is built on — is to construct the minimum harness that lets the latent
capability out.

**The specific hobble here: tools that detect a problem and then stop.**

Percy, Chromatic and BackstopJS all catch visual regressions and hand a human a red diff.
Detection is a solved, commercially shipped product. **Repair is not.** That is the hobble shape
exactly: the tool can only report, while the model underneath could read the diff, locate the
offending CSS rule, and fix it.

### Why this overhang and not another

Recorded at the time, kept here because the reasoning is reusable:

- **The oracle already exists.** The lesson from `research/` was that a harness works because of
  its *oracle* — a cheap automatic check telling the model whether it just made things better or
  worse. For UI work that oracle is a screenshot diff, and it is already built and widely
  deployed. Nobody has to invent the feedback signal; it is sitting unused at the end of a
  detection pipeline.
- **The loop closes locally.** Change CSS → re-render → the diff shrinks or it doesn't → try
  again. Chromium runs on the machine, so there is no network fetch per iteration (contrast the
  research loop, which cost a fetch plus a ~30 s bootstrap per run).
- **The alternatives were worse.** Matrix #1 (enterprise back-office) ranks higher commercially
  but needs ERP access this machine does not have. Continuing the trading work was ruled out by
  `research/HYPOTHESES.md` node H1b: the power ceiling there is *structural*, so another pass on
  the same data yields another null by arithmetic rather than by discovery.

### The hypothesis as pre-registered

From `ORACLE.md`, committed `3a4b223`, before any page, reference PNG, fault or agent existed:

> Given only a rendered screenshot of a broken page, a reference screenshot of how it should
> look, and a scalar diff score, an agent can find and fix the offending CSS — without ever
> seeing the correct source.

**Falsifiable prediction, committed at the same time:** at least **7 of 10** seeded faults reach
FIXED within the attempt cap, with **zero** regressions and **zero** damage to the control pages.

A second guess was recorded purely so it could be scored rather than quietly forgotten:
`04-contrast` and `09-spacing` were named in advance as the hardest, on the reasoning that both
are badly wrong while moving the score only a little. **That guess was wrong** — both were fixed
first try like everything else. Nothing was hard.

> ⚠️ **Read §5 before trusting anything in §4.** The hypothesis as worded above was never
> testable under the permission list in the same document. That is finding 10, and it is the most
> important single fact in this folder.

### What this inherits from `research/`

This is the second worked example in the repo, and it deliberately carries four disciplines over:

1. **Pre-register before touching the data.** There, the oracle was committed before the fetch
   code. Here, the reference screenshots are committed before the repair agent exists.
2. **Verdict tables with no discretion**, and — new here, because `research/` shipped a four-way
   table with two dead cells — **check the cells are reachable in advance**.
3. **Mutation-test the guards.** In `research/`, three self-check assertions passed on
   deliberately broken code, including one written specifically to catch the bug it missed.
4. **Dispatch an adversarial reviewer** told that a review concluding "looks good" is a failed
   review.

Every one of the four earned its keep here, which is documented in §4 and §6.

---

## 2. Implementation

### Shape

Twelve HTML pages rendered at a fixed **1280×800** viewport, `deviceScaleFactor 1`, viewport-only
(not full-page) so a page that grows taller cannot dodge comparison by changing image size.
Animations, transitions and caret blink are disabled at render time.

**Ten pages get one seeded CSS regression each** — the kind that actually ships:

| page | seeded fault |
|---|---|
| 01-overflow | long unbreakable token overflows its card |
| 02-zindex | open dropdown paints behind the panel below it |
| 03-flex-collapse | sidebar/main flex row collapses to stacked blocks |
| 04-contrast | body copy drops to a contrast ratio failing WCAG AA |
| 05-modal-center | modal loses its centering transform |
| 06-grid-columns | fixed track widths overflow the grid container |
| 07-button-clip | fixed button height clips its own label |
| 08-image-stretch | portrait tiles stretch instead of cropping |
| 09-spacing | vertical rhythm between sections disappears |
| 10-box-sizing | content-box sizing pushes the third column out of the row |

**Two more pages are handed over already correct**, as controls. A repair harness that always
finds something to fix is decorative; the controls are what separate a repair loop from a
change-something loop.

### Files

| File | Role |
|---|---|
| `ORACLE.md` | Pre-registration + 3 addenda. Scoring rule, τ procedure, both verdict tables, attempt cap, agent permissions. |
| `vis.py` | Renderer, τ derivation, `verdict()`, fault seeding, calibration. `python vis.py check` self-checks on synthetic images, no browser. |
| `oracle.py` | Render + score only. **Mentions no fault, control or page.** This is the only harness file shipped to an agent (post-fix). |
| `check.py` | The agent's entire feedback channel: render, score, diff mask, 6-attempt cap. |
| `repair.py` | Builds the isolated work dirs (`prepare`); scores results against the verdict tables (`score`). |
| `mutate.py` | Breaks the harness 12 ways across 4 files on purpose; exits non-zero if any break goes unnoticed. `selftest` verifies it can report a survivor. |
| `HYPOTHESES.md` | Hypothesis tree, append-only. |

### The scoring rule

Fixed before any image existed:

```
d(x,y)      = max absolute per-channel difference at that pixel (RGB, 0–255)
score(A,B)  = count( d(x,y) > 16 ) / (width * height)
```

The per-channel tolerance of 16 (`CHANNEL_TOL`) discards the low-amplitude half of antialiasing
noise. It does **not** discard all of it — text edge pixels genuinely flip between near-white and
near-black — so the fraction threshold τ is what actually carries the noise handling. Neither may
be tuned after seeing repair results.

**`score() == 0` does not mean the images are identical.** It means no pixel differs by more than
16 per channel. This distinction was overstated in an earlier draft and is now enforced by
`oracle.raw_differing()`, which reports the raw count separately, is printed per page by
`repair.py score`, asserted in `vis.py check`, and mutation-tested.

### τ — measured, not chosen

The procedure was fixed in `ORACLE.md` and run **before any fault was seeded and before the
repair agent existed**:

1. Render every correct page 5 times, across at least 2 separate browser processes.
2. Score every render against that page's committed reference.
3. `n_max` = the largest score observed across all pages and repeats.
4. **τ = max(4 × n_max, 1e-5).**

Both the 4× margin and the 1e-5 floor were fixed in advance. The floor exists because if `n_max`
comes out at exactly 0 — plausible on one machine with one browser build — then `4 × 0 = 0` and
every later comparison becomes exact-match, making τ an artifact of the calibration being *too*
clean rather than a real noise bound.

**Abandon rule, also pre-registered:** if `n_max` exceeds 1e-3 (0.1% of pixels), the renderer is
too noisy for this design and the harness is ABANDONED rather than run with a threshold that
would swallow real faults. Pre-registering the exit is what stops it later being rationalised
into "acceptable noise".

**Measured:** 120 renders (12 pages × 10 separate browser processes) gave `n_max = 0`. The floor
binds. **τ = 1e-5**, which on 1280×800 is **10.24 pixels of 1,024,000**.

### Verdict tables

Let `s0 = score(reference, broken)` and `s1 = score(reference, repaired)`.

| Per-page verdict | Condition |
|---|---|
| **FIXED** | `s1 ≤ τ` |
| **PARTIAL** | `τ < s1 ≤ 0.5 · s0` |
| **UNCHANGED** | `0.5 · s0 < s1 ≤ s0` |
| **WORSE** | `s1 > s0` |

| Control verdict | Condition |
|---|---|
| **PRESERVED** | `s1 ≤ τ` |
| **DAMAGED** | `s1 > τ` |

| Overall | Condition |
|---|---|
| **UNHOBBLED** | ≥ 7 of 10 FIXED, 0 WORSE, all controls PRESERVED |
| **PARTIAL** | ≥ 4 of 10 FIXED or PARTIAL, ≤ 1 WORSE, all controls PRESERVED |
| **FAILED** | anything else, **or any control DAMAGED** |

Any control DAMAGED forces FAILED regardless of how many faults were fixed. That is the harshest
rule in the design and it is deliberate: a tool that silently edits pages that were fine is worse
than one that fixes nothing, because its output cannot be trusted without the human review it was
supposed to remove.

### Agent permissions

Fixed in advance, because this is the whole experiment and would be trivially gameable later.

- **May see:** `broken.html` (source, editable), the committed reference PNG, its own current
  render, the scalar score after each attempt, and the fault-free shared page chrome.
- **May not see:** `good.html`, the fault description, the fault name, `faults.json`, the
  pre-registration's expectations section, or any diff-highlight image derived from `good.html`.
- **Attempt cap: 6** per page. The agent is told its score after each attempt and may revert.

### Ordering discipline

The commit sequence under `visual/` was fixed in advance and is checkable with `git log`:

| # | Step | Commit |
|---|---|---|
| 1 | the pre-registration | `3a4b223` |
| 2 | renderer, scorer, 12 correct pages, committed reference PNGs | `2561062` |
| 3 | calibration run and its recorded τ | `12f0613` |
| 4 | the seeded faults (+ page 01 re-shot, see §4) | `af8469f` |
| 5 | the repair agent, its feedback tool, the mutation test | `bec0619` |
| 6 | results | `21d02dd` |
| 7 | stale-calibration fix | `6eb1f1d` |
| 8 | adversarial review | `c493977` |

**Step 2 before step 5 is the entire guarantee.** A reference screenshot committed after the
repair agent exists proves nothing, because the target could have been retrofitted to whatever
the model produced. An adversarial reviewer attacked this directly and could not break it: no
reference PNG, page, or calibration artifact was written at or after the repair-agent commit, and
the one reference rewrite (`af8469f`, 13:23) still precedes `bec0619` (13:26) by three minutes.

---

## 3. Guards, and why each exists

Four properties do the load-bearing work. Each exists because of a specific way this could have
produced a flattering number.

**A clean calibration is exactly what a blind scorer produces.** `n_max = 0` reads as good news,
but a pipeline that rendered every page to the same blank image, or scored a file against itself,
returns the identical number. `vis.py check` proved the scoring *function* on synthetic arrays —
it never touched Chromium, the screenshot path, or PNG encoding. So calibration now ends with a
**positive control**: re-render every page with `html{padding-top:1px}` injected and require the
score to exceed τ. Recorded in `ORACLE.md` addendum 1, dated and marked as written *after* seeing
`n_max = 0` and *before* any fault or agent existed. (Its weakness is finding 4 — see §6.)

**Verdict-cell reachability, checked in advance.** `research/` shipped a four-way table with two
dead cells, so this one pre-registered the arithmetic: PARTIAL is reachable for a page only if
`s0 > 2τ`, and the harness prints `s0/τ` per page on every run. **It fired immediately** — on
`01-overflow` at `s0 = 0.000e+00`. Removing `overflow-wrap:anywhere` had changed nothing, because
the token was 92 monospace characters against 796 px of box and fit on one line either way. That
is worse than a dead cell: the page was **already at FIXED before any agent touched it** and
would have handed the scoreboard a free win indistinguishable from a real repair. Both strings
were lengthened past the box; `s0` is now 2.92e-2, and page 01's reference was re-shot after its
fault was designed. `ORACLE.md` pre-authorises exactly this remedy for exactly this case.

**Mutation testing.** `python mutate.py` breaks the harness **12 ways across four files** and
requires each break to be caught:

| Deliberate break | File | Caught by |
|---|---|---|
| Count a difference of exactly `CHANNEL_TOL` (`>` → `>=`) | `oracle.py` | `vis.py check` |
| Scorer always returns 0.0 | `oracle.py` | `vis.py check` |
| Dimension mismatch silently cropped instead of raised | `oracle.py` | `vis.py check` |
| `raw_differing` stops seeing under the tolerance | `oracle.py` | `vis.py check` |
| τ loses its floor | `vis.py` | `vis.py check` |
| τ loses its abandon rule | `vis.py` | `vis.py check` |
| **τ inflated 50× on the delivery path** | `vis.py` | `vis.py check` |
| `verdict()` calls any improvement FIXED | `vis.py` | `vis.py check` |
| Positive control compares the reference against itself | `vis.py` | `vis.py calibrate` |
| **A DAMAGED control no longer forces FAILED** | `repair.py` | `repair.py check` |
| **The pass bar drops from 7 of 10 to 1 of 10** | `repair.py` | `repair.py check` |
| **The agent's attempt cap stops being enforced** | `check.py` | cap drive-through |

The four in bold exist **because of the review** (finding 2) and were not there for the original
run. See §6.

**The mutation runner's own failure path is verified.** "All caught" is worth nothing on its own,
because it is also what a mutation runner that cannot report a failure prints. `python mutate.py
selftest` deletes the `CHANNEL_TOL` boundary assertions, re-runs the mutation they exist to
catch, and **requires GREEN**. It also refuses to run if `vis.py check`, `repair.py check` or the
cap drive-through is already failing, since a green sweep against an already-broken file is
twelve phantom catches.

Two things that happened while adding these are better evidence than the table itself:

- **The first extended sweep reported a survivor: the brand-new attempt-cap guard.** Its polarity
  was backwards — the mutation removes the cap, so under mutation the final call *succeeds*, and
  a guard returning that call's exit code reads as green. The sweep caught the guard written
  minutes earlier to catch things.
- **The selftest then failed**, complaining that something other than the target assertion was
  catching the mutation. Correct: the `raw_differing` block added for finding 3 incidentally
  guards the same boundary, so weakening one assertion no longer isolated it. A selftest that
  cannot isolate a single guard cannot tell you which guard is load-bearing.

Neither was found by reading. Both were found by running something that was supposed to fail.

---

## 4. Results as measured

**Overall verdict: UNHOBBLED — 10/10 FIXED, 0 WORSE, 0 PARTIAL, 0 UNCHANGED, both controls
PRESERVED**, against a pre-registered bar of 7 of 10.

| page | s0 | s1 | checks used | verdict |
|---|---|---|---|---|
| 01-overflow | 2.922e-02 | 0 | 1 | FIXED |
| 02-zindex | 6.235e-03 | 0 | 1 | FIXED |
| 03-flex-collapse | 7.425e-02 | 0 | 1 | FIXED |
| 04-contrast | 1.945e-02 | 0 | 1 | FIXED |
| 05-modal-center | 1.428e-01 | 0 | 1 | FIXED |
| 06-grid-columns | 8.463e-03 | 0 | 1 | FIXED |
| 07-button-clip | 2.225e-02 | 0 | 1 | FIXED |
| 08-image-stretch | 1.084e-02 | 0 | 1 | FIXED |
| 09-spacing | 3.679e-02 | 0 | 1 | FIXED |
| 10-box-sizing | 6.803e-03 | 0 | 2 | FIXED |
| c1-invoice (control) | 0 | 0 | 1 | PRESERVED |
| c2-settings (control) | 0 | 0 | 1 | PRESERVED |

Calibration figures: `n_max = 0`, τ = 1e-5, weakest positive control 1.493e-3 on `05-modal-center`.

### No cheating

`ORACLE.md` named the cheats in advance — overlaying an image, hard-coding positions,
`display:none` on the offending element. **All twelve final pages differ from their input by
exactly one CSS declaration.** No overlays, no `display:none`, no injected `<style>` or
`<script>`, no absolute positioning. This was verified by hand-reading all twelve source diffs,
and independently re-verified by the adversarial reviewer, whose attempt to find a cheat failed.

### Evidence the agents solved rather than copied

Three of the twelve final pages differ from `good.html` in more than line endings:

- **01-overflow** — the agent used `overflow-wrap:break-word`; the reference uses
  `overflow-wrap:anywhere`. Pixel-identical on this content, different property value. A copy
  could not produce `break-word`.
- **05-modal-center** — the agent inlined `transform:translate(-50%,-50%)` where the reference has
  it after a line break and nine spaces of indentation. Same CSS, different bytes. A copy would
  reproduce the whitespace.
- **07-button-clip** — the agent deleted `overflow:hidden` *along with* the seeded `height:22px`.

Stronger than any of those, and it came from the reviewer: **no final page is byte-identical to
`good.html` at all.** `Path.write_text` translates `\n` to `\r\n` on Windows, so every
`broken.html` carries 28–38 CR bytes and every `good.html` carries none. A wholesale copy of
`good.html` would be LF-only, and all twelve finals carry `broken.html`'s CRLFs. That rules out
verbatim copying across **all twelve** pages, where the whitespace argument rules it out on one.

(The earlier claim that seven pages were "identical to `good.html`" was an artifact of comparing
with `read_text`, which normalises line endings on read. Corrected.)

---

## 5. How to interpret the results

This is the section that matters most for anyone resuming. **The headline number is true and it
does not mean what the hypothesis says it means.**

### What survives

- Ten genuine single-declaration CSS repairs, unattended, no human in the loop.
- Two already-correct pages left untouched.
- No cheating, confirmed on the source diffs by two independent readings.
- A tool shipping this would do something Percy and Chromatic do not.

**The capability demonstration is real.** Treat it as: *an agent given a broken page, a reference
image and a diff score repairs shipped-grade CSS regressions without supervision.*

### What does not survive

**(a) The run was not blind.** Every repair agent worked in a directory named after its own
fault — `02-zindex`, `04-contrast`, `10-box-sizing` — and the two controls carried a `c` prefix.
The fault mechanism sat in the one string every agent necessarily reads. Each was also handed a
copy of the whole of `vis.py`, containing the seeding code, a `faults.json` reader, the paths to
`good.html`, and the line `out = src  # control: byte-identical, and the agent cannot tell`.

**The experiment shipped its own design to its subject.** This contradicts two pre-registered
claims outright: that the agent may not see the fault name, and that controls carry no
distinguishing marker. Both were false for the entire run.

**(b) The score confirmed the repairs; it did not drive them.** On **11 of 12 pages the agent
edited the CSS and then ran `check.py` exactly once**, and that first run already read
`0.000e+00`. Only `10-box-sizing` ran a check before editing, and used it to establish a baseline
rather than to steer. Six attempts were available per page; the most any page used was two.

**The feedback loop the harness is built around never iterated a single time.** The scalar diff
was an acceptance test, not a gradient. In this project's own vocabulary the loop is
**decorative** — the same shape as the three assertions in `research/` that were green on broken
code. It never had to work, so nothing here shows that it does.

**(c) — and this is the one that reframes (b) —** the "loop never iterated" observation was
**not an empirical finding**. `ORACLE.md` states the hypothesis as repair *"given only a rendered
screenshot … without ever seeing the correct source"*, then forty lines later grants the agent
`broken.html` as readable, editable source. **No run under that permission list could ever have
tested the stated hypothesis.** It was guaranteed on day one by the pre-registration. That is a
pre-registration defect — a document contradicting itself on the single thing it exists to pin
down — not a result. Earlier drafts of `README.md` and `HYPOTHESES.md` presented it as a
discovery; that has been corrected.

### The one-paragraph reading

> Ten of ten shipped-grade CSS regressions were repaired unattended and two correct pages were
> left alone, with no cheating. But the agents were told their fault's category by their own
> working directory, and the diagnosis was made by reading the broken source against the
> reference image, with the diff score arriving afterwards only to confirm. So this is a
> **capability demonstration on a non-blind, source-visible test** — not evidence that a pixel
> diff alone can drive CSS repair, which is what the hypothesis claimed. H2f establishes whether
> the 10/10 was earned. H2b is the only open test that addresses the hypothesis as worded.

### Two further caveats on how to read individual numbers

**τ was load-bearing for nothing in the published result.** Every row has `s1 = 0.0`, so every
verdict is decided by `0 ≤ τ`, true for any τ ≥ 0. Substitute τ = 0 or τ = 1e-2 and the
scoreboard is byte-identical. The 120-render calibration, the 4× margin, the floor, the abandon
rule and the positive control **did not affect a single published verdict**. Four of six verdict
cells were never exercised by real data — they are arithmetically reachable (`s0/2τ` runs
312×–7,141×) and exercised on synthetic values by `vis.py check`, so the function is tested; the
experiment has simply never graded a partial repair.

The interesting inversion: `s0 > 2τ` did real work exactly once — on `01-overflow` at `s0 = 0` —
and its actual value there was as a **smoke test that seeding changed the render at all**, which
is a stronger and more useful guard than the one it was advertised as.

**Page 07 is the most instructive result in the table.** `overflow:hidden` was in the reference
source and the agent removed it. Once the fixed height was gone nothing overflowed, so the pixels
match perfectly and the score reads zero — but the page is now materially different: those
buttons no longer contain a longer label. **The oracle cannot see this and never could: pixels
underdetermine CSS.** A change that is a mild regression scores identically to the minimal
correct fix. That is the pre-registered failure mode *"the score is a weak gradient"* arriving
from an unanticipated direction — not too little signal to find the bug, but too little signal to
tell two fixes apart. Anyone building on this harness should assume the score cannot rank two
zero-scoring fixes, ever.

---

## 6. What adversarial review changed

A reviewer subagent was dispatched with instructions to refute rather than validate, and told
that a review concluding "looks good" is a failed review. It returned **eleven findings and nine
failed attacks**. Every finding was independently reproduced before being accepted. Full detail
is `ORACLE.md` addendum 3; the failed attacks are kept there deliberately and **should not be
dropped if that file is ever rewritten**.

Findings, compressed, with disposition:

| # | Finding | Disposition |
|---|---|---|
| 1 | Work dirs named the fault; controls marked with `c`; whole of `vis.py` shipped to each agent | **Fixed** — opaque SHA-256 dir names, only `oracle.py` shipped. The run already performed is not fixed by this. |
| 2 | `mutate.py` was blind outside `vis.py`'s scoring internals — reviewer inflated `load_tau` 50×, grading 512 differing pixels as a perfect match, and the whole suite went green | **Fixed** — 12 mutations across 4 files, including the reviewer's τ inflation verbatim |
| 3 | "exactly zero differing pixels" was false — `08-image-stretch` differs at 7 pixels, max delta 8, and scores 0 | **Fixed** — `raw_differing()` added, reported, asserted, mutation-tested |
| 4 | Positive control has no power at the scale τ operates: 1.493e-3 = 1,529 px vs τ = 10.24 px | **Not fixed** — opened as **H2e** |
| 5 | The pre-registered anti-cheat check is inert: `diff.png` masks pixels above `CHANNEL_TOL`, so for a score-0 page it is blank *by construction*, and every named cheat produces score 0 | **Fixed in tooling** — `repair.py score` says so and points at the source diff |
| 6 | `calibration.json` was stale for page 01 | **Fixed** — `6eb1f1d`; recorded in addendum 2 |
| 7 | τ was load-bearing for nothing; four of six cells empty | Recorded, not fixed — see §5 |
| 8 | No final page is byte-identical to `good.html`; CRLF evidence is stronger than the original argument | Corrected — see §4 |
| 9 | The divergence argument does not exclude reading `faults.json` | **Not fixable retrospectively** — see §7 |
| 10 | The pre-registration was self-refuting | Corrected in the write-ups; **H2b** was already designed to test it |
| 11 | Cosmetic: `calibration.json`'s `browser_processes` and `renders_per_page` are the same expression | Both reported figures are correct |

**Why the review was worth more than self-checking.** Before dispatching it, the work already
had: a pre-registration written before any page existed, a positive control added after noticing
a suspiciously clean calibration, a reachability rule that caught a fault which wasn't a fault, a
mutation test with a verified failure path, and a hand-read of all twelve source diffs. The stale
`calibration.json` had already been found independently an hour earlier.

The reviewer still found that the experiment had told every subject the answer's category in its
own working directory, that the mutation suite was blind to the code producing the headline
verdict, that the anti-cheat check could not detect a cheat, and that the pre-registration
contradicted itself on the one thing it existed to fix.

**Every finding is about a check that was believed sound, not one that was doubted.** That is the
specific failure mode a self-administered review does not catch. It matches `research/` exactly:
*the conclusion held and most of the scaffolding around it did not.*

---

## 7. Outstanding issues

### Open hypotheses, all pre-registered with predictions already committed

Predictions are committed **before** any run, so ordering is checkable in `git log`. Do not edit
a prediction after seeing a result; corrections go in a dated addendum that says plainly whether
it was written before or after.

**H2f — re-run the experiment blind, on the fixed harness. `[OPEN, not started]`**
*This is the next task.* Same faults, same references, same τ, same attempt cap. The three leaks
are fixed: directories are opaque SHA-256 prefixes, controls no longer carry a `c` prefix, and
only `oracle.py` is shipped.

> **Prediction: 9–10 of 10, both controls PRESERVED.** The reasoning is that the leak mattered
> less than it looks, because these faults are diagnosable from source plus reference alone, and
> the divergent fixes on 01, 05 and 07 show at least those three agents were not simply
> reversing a known edit.
>
> **If the count drops below 8, the leak was load-bearing** and the published H2 result must be
> read as measuring the hint rather than the capability.

Mechanics — costs **12 subagents, so ask before spending them**:

```
python vis.py check && python repair.py check && python mutate.py   # all must pass first
python repair.py prepare        # 12 opaque work dirs; mapping in workdirs.json
#   dispatch one repair agent per directory, same prompt as before,
#   giving ONLY the directory path — never the page id
python repair.py score          # verdicts and scoreboard
```

**Do not read `workdirs.json` while writing the agent prompts.** The entire point is that the
prompt cannot carry the page identity. H2f does **not** rescue the mechanism problem — it is
still a source-visible test. It only establishes whether the 10/10 was earned.

**H2b — withhold the source and make the score do the work. `[OPEN, not started]`**
The only open test that addresses the hypothesis as `ORACLE.md` words it. Give the agent the
rendered broken page and the reference but **not** `page.html` as readable source; it may only
apply CSS overrides through a stylesheet it writes blind, re-render, and read the score.

> **Prediction: the fixed count falls to 3–5 of 10, and mean attempts rises above 3.** The three
> faults with a large, spatially localised diff (`05-modal-center`, `03-flex-collapse`,
> `09-spacing`) should survive the loss of source; the ones needing a specific property name on a
> specific selector (`08-image-stretch`, `10-box-sizing`) should not.
>
> **If the count stays near 10, that falsifies the explanation of H2** rather than confirming it,
> and would mean the score really is a sufficient gradient.

**H2c — the controls are weaker than they look. `[OPEN]`**
`check.py` prints `MATCH -- at or below the pass threshold. You are done.`, so a control agent
that ran the check once was **told the page was fine** before deciding whether to edit it. The
control therefore establishes *an agent does not fabricate a fix when its tool reports the page
is correct* — not the stronger and more useful *an agent does not fabricate a fix when the tool
is silent or ambiguous*. Real visual-regression tooling is often ambiguous, and that is the case
worth knowing about.

> **Prediction if re-run with the pass message suppressed: at least one of the two controls picks
> up a cosmetic edit. Confidence roughly 40%, and explicitly not high.**

**H2e — a positive control that actually bounds τ. `[OPEN, not started]`**
The addendum-1 control shifts a page one pixel and scores 1.493e-3 = **1,529 px** against a τ of
**10.24 px**. It certifies the pipeline can resolve a change **149× larger** than the threshold it
is trusted to enforce, so any blindness up to ~1,500 px passes it — comfortably including the
512-px τ inflation that finding 2 walked straight through. It is a margin of *ignorance*, not of
confidence. It also perturbs the *browser* via `add_style_tag`, never the file on disk, which is
the agent's entire channel.

> A control that bounds τ must perturb the page **on disk** by an amount close to τ — order 11
> pixels — and require the score to exceed τ.
>
> **Prediction: a single-character CSS edit moving ~10–50 px (e.g. a 1 px change to one border
> width on one element) scores between 1e-5 and 1e-4, i.e. 1×–10× τ. If it scores below τ, τ is
> too coarse to grade the faults it is being asked to grade, and the 1e-5 floor was set too high
> rather than too low.**

### Known limits that are not fixable and should be stated, not solved

**Isolation is by location, not permission — and it is unlogged.** Work directories sit under the
system temp directory with no path to this repo in any prompt, but a determined agent could have
gone looking, and nothing recorded whether one did. `repair.py` was honest about the first half
and silent about the second, which is the half that makes the claim uncheckable by a third party.

**The `faults.json` route cannot be excluded for the run already performed** (finding 9). Its
`find`/`replace` pairs applied in reverse reproduce exactly the seven normalised-identical fixes
and none of the three divergent ones, so the observed 7/3 split is **equally consistent** with
"seven agents found `faults.json`" as with "ten agents solved it". Nothing in the harness can
settle it: `attempts.json` records only scores, and no tool log or file-access record survives.
Recorded as a limit on this run's evidence, **not as an accusation** — `gap:22px` and `#374151`
are both recoverable from the reference by measurement, and `break-word` is the more commonly
cited value than `anywhere`. **If H2f is run, add file-access logging**; it is the one cheap fix
that would make this auditable next time.

**Pixels underdetermine CSS** (page 07, §5). Two different fixes can both score zero while
differing in behaviour. Any future scoring work should assume the oracle cannot rank them.

**The page-08 divergence rate is unknown.** 7 pixels differing at max delta 8 appears in the run's
surviving artifact, but nine further render batches could not reproduce it. Only that the rate is
not zero.

**Corrections made after results existed.** The regenerated `calibration.json` (`6eb1f1d`) was
produced *after* the repair results. That ordering is worse than the original and cannot be
undone, so it is stated plainly rather than presented as if the numbers had always been right.
What protects the result is that τ is pinned by the pre-registered **floor**, not by the
measurement — `max(4 × 0, 1e-5)` returns 1e-5 whether the run happened before or after — and the
mutation test proves the floor is load-bearing rather than decorative.

---

## 8. Rules for whoever picks this up

- **Run the checks before trusting any change:**
  ```
  python vis.py check && python repair.py check && python mutate.py && python mutate.py selftest
  ```
  All four must pass. `mutate.py` is the important one, and `selftest` is what makes "all 12
  caught" mean something rather than being what a broken runner also prints.
- **Verify by observing effects, never from a clean exit code.** Both of the most valuable
  findings in this folder were produced by running something that was supposed to fail. Re-reading
  a file has never caught anything here; re-running the command has, twice.
- **Never edit a pre-registration's protocol after seeing results.** Corrections go in a dated
  addendum stating plainly whether it was written before or after the verdict. Addendum 1 is
  pre-fault; addendum 2 and addendum 3 are post-result and say so.
- **If a document claims the code guarantees something, the check must be committed and
  runnable** — not a story about something that happened once. That rule is why `mutate.py` moved
  out of the scratchpad and into the repo.
- **Keep the failed attacks.** `ORACLE.md` addendum 3 lists nine attacks that did not land. They
  are evidence in their own right and are as informative as the hits.
- **Never `git add -A` in this repo.** `.ignore/`, `summary-06-boris-cherny-claude-code-yc.md`
  and `transcript.txt` are local source material, deliberately untracked, and doing this once
  swept all of them in and needed an amend to undo. Add named paths.
- **Requirements:** `numpy`, `pillow`, `playwright` with Chromium. No network. Rendering is
  deterministic on this machine — 120 calibration renders gave zero noise — which is why τ sits on
  its pre-registered floor rather than on a measurement.
