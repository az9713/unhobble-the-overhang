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
