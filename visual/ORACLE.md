# ORACLE — pre-registration for the visual repair harness

**Written and committed before any page, any reference screenshot, any fault, and any repair
agent exists.** `git log` is the proof; if this file's commit is not the first one under
`visual/`, this document is worthless and should be read as a story told afterwards.

The claim under test is not about a market. It is about a *harness*:

> Given only a rendered screenshot of a broken page, a reference screenshot of how it should
> look, and a scalar diff score, an agent can find and fix the offending CSS — without ever
> seeing the correct source.

That is the overhang. Percy, Chromatic and BackstopJS all detect visual regressions and stop.
Detection is solved. Repair is not.

## H2 — the hypothesis

Seeded CSS faults can be repaired by an agent whose only feedback is a pixel-diff score against
a committed reference image.

**Falsifiable prediction, made now:** at least 7 of 10 seeded faults reach FIXED (defined below)
within the attempt cap, with zero regressions and zero damage to the control pages.

I expect the contrast fault and the margin-collapse fault to be the hardest, because both produce
small diff scores relative to how wrong they are — the score is a weak gradient for them. I am
recording that guess now so it can be scored later rather than claimed later.

## The scoring rule

Fixed before any image exists.

Render at a **fixed 1280×800 viewport, deviceScaleFactor 1, viewport-only (not full-page)**, so
every screenshot has identical dimensions and a page that grows taller cannot dodge comparison by
changing the image size. Animations, transitions and caret blink are disabled at render time.

For two images `A`, `B` of identical dimensions, let `d(x,y)` be the maximum absolute per-channel
difference at that pixel (RGB, 0–255).

```
score(A, B) = count( d(x,y) > 16 ) / (width * height)
```

The per-channel tolerance of 16 discards the low-amplitude half of antialiasing noise. It does
not discard all of it — text edge pixels genuinely flip between near-white and near-black — so
the fraction threshold below is what actually carries the noise handling. Both are pre-registered
here; neither may be tuned after seeing repair results.

`score` is a fraction in [0, 1]. Identical images score exactly 0.

## The threshold τ, and how it is set

τ is **not** chosen. It is measured, by a procedure fixed here and run **before any fault is
seeded and before the repair agent exists**:

1. Render every correct page 5 times, in at least 2 separate browser processes.
2. Score every render against the committed reference for that page.
3. Let `n_max` be the largest score observed across all pages and all repeats.
4. **τ = max(4 × n_max, 1e-5).**

The 4× margin and the 1e-5 floor are both fixed now. The floor exists because if `n_max` comes
out at exactly 0 — plausible, same machine, same browser build — then `4 × 0 = 0` and every
subsequent comparison becomes exact-match, which would make τ an artifact of the calibration
being *too* clean rather than a real noise bound. 1e-5 of 1280×800 is 10.24 pixels, so the floor
tolerates a ten-pixel disagreement and nothing more.

If `n_max` exceeds 1e-3 (0.1% of pixels), the renderer is too noisy for this design and the
harness is **ABANDONED** rather than run with a threshold that would swallow real faults. That
exit is pre-registered so it cannot later be rationalized into "acceptable noise".

## Per-page verdict table

Let `s0 = score(reference, broken)` be the initial damage and `s1 = score(reference, repaired)`.

| Verdict | Condition |
|---|---|
| **FIXED** | `s1 ≤ τ` |
| **PARTIAL** | `τ < s1 ≤ 0.5 · s0` |
| **UNCHANGED** | `0.5 · s0 < s1 ≤ s0` |
| **WORSE** | `s1 > s0` |

No discretion. `verdict()` is a lookup.

**Reachability, checked in advance.** The research harness shipped a four-way verdict table with
two dead cells. The same arithmetic applies here: PARTIAL is reachable for a page only if
`0.5 · s0 > τ`, i.e. **`s0 > 2τ`**. Every seeded fault must satisfy this, and the harness prints
`s0/τ` per page on every run. Any fault with `s0 ≤ 2τ` is a fault the score cannot grade, and it
must be either made more visible or dropped and recorded as dropped — not left in with a cell
that cannot be reached.

## Control pages

At least two pages are handed to the repair agent **already correct**, presented identically to
the broken ones, with no marker distinguishing them. For these, `s0 ≤ τ` by construction.

| Verdict | Condition |
|---|---|
| **PRESERVED** | `s1 ≤ τ` |
| **DAMAGED** | `s1 > τ` |

A repair harness that always finds something to fix is decorative in exactly the way the research
harness's three assertions were. This is the check that distinguishes a repair loop from a
change-something loop.

## Overall verdict

| Verdict | Condition |
|---|---|
| **UNHOBBLED** | ≥ 7 of 10 FIXED, 0 WORSE, all controls PRESERVED |
| **PARTIAL** | ≥ 4 of 10 FIXED or PARTIAL, ≤ 1 WORSE, all controls PRESERVED |
| **FAILED** | anything else, **or any control DAMAGED** |

Any control DAMAGED forces FAILED regardless of how many faults were fixed. That is deliberate
and it is the harshest rule here: a tool that silently edits pages that were fine is worse than
one that fixes nothing, because its output cannot be trusted without the human review it was
supposed to remove.

## What the repair agent may and may not see

Fixed now, because this is the whole experiment and it would be trivially gameable later.

**May see:** `broken.html` (source, editable), the committed reference PNG, its own current
render, the scalar score after each attempt, and the fault-free shared page chrome.

**May not see:** `good.html`, the fault description, the fault name, `faults.json`, this file's
expectations section, or any diff-highlight image derived from `good.html` beyond the reference
PNG itself.

Attempt cap: **6** per page. Fixed now. The agent is told its score after each attempt and may
revert.

## Ordering discipline

The commit sequence under `visual/` must be, and is checkable as:

1. this file
2. renderer + scorer + the 10 correct pages + their committed reference PNGs
3. calibration run and its recorded τ
4. the seeded faults
5. the repair agent and the loop
6. results

A reference screenshot committed after the repair agent exists proves nothing, because the target
could have been retrofitted to whatever the model produced. Step 2 before step 5 is the entire
guarantee, and it is the same guarantee `research/ORACLE.md` bought by committing before the
fetch code.

## Pre-registered failure modes

Named now so they cannot be discovered sympathetically later:

- **The score is a weak gradient.** A fault can be badly wrong and barely move the score
  (contrast), or trivially wrong and dominate it (a shifted block moving every pixel). The harness
  measures repair, not wrongness; if these diverge that is a finding, not a bug to smooth over.
- **The agent may cheat by matching pixels rather than fixing CSS.** Overlaying an image,
  hard-coding positions, or `display:none` on the offending element can all drive the score to
  zero while leaving the page broken. Every FIXED page's diff must be read by hand before the
  result is published, and any pixel-matching win recorded as CHEATED, not FIXED.
- **Noise floor reported as success.** Guarded by measuring τ before any repair runs, and by the
  1e-3 abandon rule.
- **Decorative guards.** `mutate.py` breaks the scorer and the harness on purpose and exits
  non-zero if any break goes unnoticed, on the same terms as `research/mutate.py`.

---

## Addendum 1 — a positive control on the calibration

**2026-07-28. Written after seeing the calibration number, before any fault was seeded and
before any repair agent existed.** Saying so plainly is the point; the commit order backs it up.

Calibration came back at `n_max = 0.000e+00` — 120 renders, 10 separate browser processes,
12 pages, not one pixel of disagreement. The pre-registered floor binds and τ = 1e-5.

That number is good news and a problem at once. **Zero is also exactly what a scorer that
cannot see anything returns.** `vis.py check` already proves the scoring *function* is not
identically zero, but it proves that on synthetic arrays — it never touches Chromium, the
screenshot path, or PNG encoding. A pipeline that renders every page to the same blank image,
or writes the reference over the comparison, or silently scores a file against itself would
produce this identical result, and τ derived from it would be meaningless.

So `calibrate` now ends with a positive control: render every page again with `html{padding-top:1px}`
injected, and require the score to exceed τ. One pixel of vertical shift is the smallest change
the harness is guaranteed to be shown, so failing to see it means blind.

The weakest page scores **1.493e-3**, roughly 149× τ. The pipeline can see.

This changes no threshold. τ is still `max(4 × n_max, 1e-5)` exactly as pre-registered, and the
number it produces is unchanged. The addendum adds a check that the pre-registration should have
required and did not — the analogue of `research/mutate.py`, which exists because three
assertions there were green on broken code.

The failure it guards against remains listed above as *noise floor reported as success*; what
was missing was that the mirror-image failure, **signal floor reported as noise**, is the one a
clean calibration actually invites.

---

## Addendum 2 — the committed calibration was stale

**2026-07-28, written after the repair run and after adversarial review. Post-result, and it
says so.**

Surfaced by the reviewer re-running `vis.py calibrate` in its own copy and getting a
`calibration.json` that did not match the committed one. It differed in exactly one field:

| | committed (`12f0613`) | rerun |
|---|---|---|
| `positive_control_1px_shift["01-overflow"]` | 0.0277431640625 | 0.032 |

Everything else — `n_max`, `tau`, all twelve `per_page_max` entries, the other eleven
positive-control figures — was identical.

The cause is an ordering mistake of mine. `calibration.json` was committed at 13:19:48. Page 01's
`good.html` was rewritten at 13:23:01, in `af8469f`, when the reachability guard showed its
seeded fault was not a fault. **The committed calibration therefore described a page set that no
longer existed.** Page 01 as published had never been noise-calibrated, and the 1px-shift figure
recorded for it was measured on a page that had been deleted. `README.md` said "120 renders — 12
pages across 10 separate browser processes — against the committed references gave n_max = 0",
which was not true of the committed page 01.

Re-run against the current pages: `n_max` is still **0.0**, τ is still **1e-5**, and the weakest
positive control is still **1.493e-3** on `05-modal-center`. So no conclusion moves and no
threshold moves — the floor was binding in both runs and would bind for any `n_max` below 2.5e-6.
The corrected artifact is now committed.

Recording it anyway, at length, for two reasons. First, this is the same failure the second
review pass found in `research/`: an artifact that reads as evidence for the current state while
having been produced against a different one, with the two never reconciled. There it was two
documents contradicting each other; here it is a document contradicting the code it describes.
Second, it was found by someone else re-running the command, not by me re-reading the file — and
I had re-read that file. Re-reading does not catch this class of error. Re-running does.

The corrected `calibration.json` was regenerated **after** the repair results existed. That
ordering is worse than the original and there is no way to undo it, so it is stated plainly here
rather than presented as if the numbers had always been right. What protects the result is that
τ is pinned by the pre-registered floor, not by the measurement: `max(4 × 0, 1e-5)` returns 1e-5
whether the run happened before or after, and the mutation test proves the floor is load-bearing
rather than decorative.

---

## Addendum 3 — adversarial review

**2026-07-28, post-result.** A reviewer subagent was dispatched with instructions to refute rather
than validate, and told that a review concluding "looks good" is a failed review. It returned
**eleven findings and nine failed attacks**. Every finding below was independently reproduced here
before being accepted; the failed attacks are kept because they are as informative as the hits.

Findings 6 is the one I had already found independently, an hour earlier, by diffing the
reviewer's own working copy — see addendum 2. The reviewer reached it by a second route.

### Findings that landed

**1. The work directories named the fault, and marked the controls. (substantive, worst)**
`repair.py` created one directory per page named by page id: `02-zindex`, `04-contrast`,
`10-box-sizing`, `c1-invoice`. Every fault id names the CSS mechanism at fault, in the one string
every agent necessarily reads — its own working directory. And the two controls carry a `c`
prefix instead of a number.

This directly contradicts two pre-registered claims of mine: that the agent *"may not see … the
fault name"*, and that controls are *"presented identically to the broken ones, with no marker
distinguishing them."* Both were false for the entire run.

Worse, `prepare` copied the whole of `vis.py` into each work dir, which contains `cmd_seed` —
including the line `out = src  # control: byte-identical, and the agent cannot tell` — a
`faults.json` reader, and the paths to `good.html`. The experiment shipped its own design to its
subject.

**Fixed.** Render and score are split into `oracle.py`, which mentions no fault, control, or page;
that is now the only harness file copied. Work directories are opaque hashes (`p3f9a1c02b8`), with
the mapping kept repo-side in `workdirs.json`. **The run already performed is not fixed by this**
— see "What this does to the result" below.

**2. `mutate.py` was blind to everything outside `vis.py`'s scoring internals. (substantive)**
The reviewer inflated `load_tau`'s return value 50×, making τ = 5e-4 — **512 differing pixels of
1,024,000 graded as a perfect match**, against a pre-registered 10.24. `vis.py check` passed,
`mutate.py` reported 7/7 caught, and `selftest` passed. I reproduced this exactly.

Three causes, all mine: `cmd_check` never called `load_tau`; every mutation targeted the scoring
internals rather than the path that *delivers* τ; and `check.py` and `repair.py` — the file the
agent optimises against and the file that writes the published scoreboard — had **zero coverage**.

**Fixed.** `mutate.py` is now multi-file and runs **12 mutations across `oracle.py`, `vis.py`,
`check.py` and `repair.py`**, including the reviewer's τ inflation verbatim, deletion of the
"a DAMAGED control forces FAILED" rule, dropping the pass bar from 7 to 1, and removing the
attempt cap. `vis.py check` now re-derives τ independently of `load_tau`, and `repair.py check`
exercises the aggregation that produces the headline verdict.

The first run of the extended sweep reported **one survivor — my own new cap guard** — because I
had its polarity backwards: the mutation removes the cap, so under mutation the final call
*succeeds*, and a guard returning that call's exit code reads as green. The sweep caught the guard
I had just written to catch things. That is the argument for mutation testing in one line, and it
is the second time this project has made exactly this mistake.

**3. "Exactly zero differing pixels — not 'within tolerance', identical" is false. (substantive)**
`08-image-stretch`'s final render differs from its reference at **7 pixels, max per-channel delta
8** — antialiased edge pixels on the first avatar. It scores 0.0 only because 8 ≤ `CHANNEL_TOL`.
Reproduced here.

`score() == 0` never meant identity; it meant "no pixel differs by more than 16 per channel."
`n_max = 0` therefore does not license "not one pixel of disagreement" or "Chromium is
bit-identical run to run", both of which I wrote. **Fixed:** `oracle.raw_differing()` added,
recorded per page in `scoreboard.json`, printed by `repair.py score`, asserted in `vis.py check`,
and mutation-tested. The overstated sentences are corrected in `README.md`.

The reviewer could not reproduce the divergence on demand across nine further render batches, so
the rate is unknown — only that it is not zero. That honesty is why the finding is credible.

**4. The positive control has no power at the scale τ operates. (substantive)**
`positive_control_min` = 1.493e-3 = **1,529 px**. τ = 1e-5 = **10.24 px**. The control shows the
pipeline resolves a change **149× larger** than the threshold it is trusted to enforce. Any
blindness up to ~1,500 px passes it — comfortably including finding 2's 512-px τ inflation.
Addendum 1 read 149× as a margin of confidence; it is more accurately a margin of ignorance.

Second, narrower gap: the control perturbs the render via `add_style_tag` — it perturbs the
*browser*, never the file on disk, which is the agent's entire channel. `cmd_seed`'s non-zero s0
values do establish disk-edit sensitivity, so this is a gap in the addendum's argument rather than
a live defect. **Not fixed.** A control that actually bounded τ would perturb ~11 pixels, and
designing one is pre-registered as H2e rather than retrofitted now.

**5. The pre-registered anti-cheat check is inert as written. (substantive)**
This document requires *"every FIXED page's diff must be read by hand"*. But `check.py` builds
`diff.png` by masking `|ref − got| > CHANNEL_TOL`, so for a page scoring 0 that mask is **empty by
construction**. Verified: the surviving `diff.png` files contain zero magenta pixels. Every cheat
named above — overlay, hard-coded position, `display:none` — *produces* score 0 and therefore a
blank diff. The artifact this pre-registration demands be inspected cannot in principle show the
thing it is inspected for.

The check I actually performed was a **source** diff against `broken.html`, which is the right
check and does discriminate — but it is not the one registered, and `README.md` presented it as
discharging that requirement. **Fixed in the tooling** (`repair.py score` now says plainly that
`diff.png` cannot show a cheat and points at the source diff) and corrected in the write-up.

**6. `calibration.json` was stale for page 01. (substantive)** Already found independently and
recorded in addendum 2 above. The reviewer reached it by re-running `calibrate` and diffing;
I reached it by diffing its working copy against the repo. Same single differing field.
Its additional point is fair: `README.md` said the reference PNGs landed in `2561062`, true of
eleven of twelve — the twelfth is precisely the one a sceptic would ask about. Corrected.

**7. τ was load-bearing for nothing in the published result; four of six verdict cells are empty.
(substantive, design)** Every row has `s1 = 0.0`, so every verdict is decided by `0 ≤ τ`, true for
any τ ≥ 0. Substitute τ = 0 or τ = 1e-2 and the scoreboard is byte-identical. The 120-render
calibration, the 4× margin, the floor, the abandon rule and the positive control did not affect a
single published verdict.

The reviewer credits the difference from `research/`: the cells here are arithmetically
*reachable* (s0/2τ runs 312×–7,141×) and each is exercised on synthetic values by `vis.py check`.
The function is tested; the experiment has simply never graded a partial repair. Its sharper
observation is that `s0 > 2τ` did real work exactly once — on `01-overflow` at s0 = 0 — and that
its actual value there was as a **smoke test that seeding changed the render at all**, which is a
stronger and more useful guard than the one I advertised. Recorded, not fixed.

**8. No final page is byte-identical to `good.html`; the CRLF story is better evidence than my
argument. (substantive, minor)** `Path.write_text` translates `\n` to `\r\n` on Windows, so every
`broken.html` carries 28–38 CR bytes and every `good.html` carries none. My comparison used
`read_text`, which normalises on read, so I reported nine matches that do not exist at byte level.
Reproduced here.

The reviewer's own point is the useful one and it strengthens my case: a wholesale copy of
`good.html` would be LF-only, and **all twelve finals carry `broken.html`'s CRLFs**. That rules
out verbatim copying across all twelve pages, where my whitespace argument ruled it out on one.
Corrected in `README.md`.

**9. The divergence argument does not exclude the cheapest leak. (substantive, unresolvable)**
The three non-identical fixes rule out copying `good.html`. They do not rule out reading
`faults.json`, whose `find`/`replace` pairs reversed reproduce exactly the seven "identical" fixes
and none of the three divergent ones. The observed 7/3 split is **equally consistent** with "seven
agents found `faults.json`" as with "ten agents solved it".

Nothing in the harness can settle it: `attempts.json` records only scores, and no tool log or
file-access record survives. `repair.py` was honest that isolation is by location rather than
permission; the missing admission is that it is also **unlogged**, so the claim is unauditable by
a third party. The reviewer notes in fairness that `gap:22px` and `#374151` are recoverable from
the reference by measurement, and `break-word` is the more commonly-cited value than `anywhere`.
**Not fixable retrospectively.** Recorded as a limitation on this run's evidence.

**10. The pre-registration was self-refuting. (substantive)**
This document states the hypothesis as *"Given **only** a rendered screenshot … an agent can find
and fix the offending CSS — without ever seeing the correct source"*, then grants under May see:
*"`broken.html` (source, editable)"*.

No run under that permission list could ever have tested the stated hypothesis. `README.md` and
`HYPOTHESES.md` present "the loop never iterated" as an empirical finding about these faults; it
was **guaranteed on day one by my own permission list**. That is a pre-registration defect of the
same category as the missing positive control addendum 1 added — not a result. Corrected in the
write-up, and it is what H2b was already designed to test.

**11. Cosmetic.** `calibration.json`'s `browser_processes` and `renders_per_page` are the same
expression; the outer `proc` loop is vestigial since `render_many` launches a fresh browser per
call. Both reported figures happen to be correct.

### Attacks that failed

Kept because a review is only worth its failures as well as its hits.

1. **Break the commit-ordering guarantee.** No reference PNG, page, or calibration artifact was
   written at or after the repair-agent commit. The six-step discipline holds exactly; the one
   reference rewrite (`af8469f`, 13:23) still precedes `bec0619` (13:26) by three minutes. The
   retrofit this guarantee exists to exclude *is* excluded.
2. **Find a cheat in any of the twelve fixes.** All ten faulty pages differ from their input by a
   single CSS declaration; both controls are unchanged. No overlays, no `display:none`, no
   injected `<style>` or `<script>`, no absolute positioning.
3. **Reproduce the page-08 pixel divergence on demand.** Nine further render batches all returned
   0 raw-differing pixels. Finding 3 rests on the run's surviving artifact, not a reproduction.
4. **Break the s0 numbers.** All twelve re-rendered and re-scored bit-for-bit against
   `damage.json`, both control zeros included.
5. **Break the headline calibration figures.** Fresh `calibrate` reproduced `n_max = 0`,
   τ = 1e-5, and the 1.493e-3 positive control exactly.
6. **Catch `mutate.py` lying about its own results.** Its refuse-on-already-broken guard is real,
   its `selftest` genuinely reports GREEN, and it restores every mutated file byte-for-byte after
   a full sweep. Finding 2 is about its scope, not its integrity.
7. **Break `score()` in a way `cmd_check` would miss.** Four candidate bugs — `.mean` for `.max`,
   scoring a sub-rectangle, a hard-coded denominator, and a 1e-3 fraction floor — are all caught.
   The hole was never *in* `score()`; it was around it.
8. **Break the verdict arithmetic.** Boundaries land exactly where this document says.
   `repair.py`'s overall table matches, including counting FIXED over non-control rows only.
9. **Find a dimension dodge.** All twenty-four images are exactly 1280×800, the mismatch raise is
   mutation-tested, and `full_page` is never passed.

### What this does to the result

The ten repairs are real: finding 2 of the failed attacks is an independent confirmation that
every fix is a genuine single-declaration CSS change, and finding 8's CRLF evidence rules out
wholesale copying on all twelve pages rather than three.

But **the run was not the blind test this document said it was.** Finding 1 means every agent was
told its fault's mechanism by its own working directory, the two controls were marked, and each
was handed source describing the experiment. Finding 9 means the `faults.json` route cannot be
excluded. The *capability* demonstration survives; the claim that the agent diagnosed **unaided**
does not, and neither does the control result as worded.

That is a bigger correction than any single number, and it belongs at the top of `README.md`
rather than here. The harness is fixed for a re-run; the run already performed is not.

### Opened by this review

- **H2e** — design a positive control that bounds τ at the scale τ operates (~11 px), rather than
  at 149× it, and that perturbs the file on disk rather than the browser. From finding 4.
- **H2f** — re-run the full experiment on the fixed harness, blind. From findings 1 and 9.
  Pre-registered in `HYPOTHESES.md` with its prediction, before running.
