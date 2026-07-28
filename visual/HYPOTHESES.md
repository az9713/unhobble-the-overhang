# Hypothesis tree — visual regression repair

Append-only. Each node records its prediction before the run and its verdict after.

---

## H2 — pixel-diff feedback is enough to drive CSS repair

**Pre-registered** in `ORACLE.md`, committed `3a4b223`, before any page existed.

> Given only a rendered screenshot of a broken page, a reference screenshot, and a scalar diff
> score, an agent can find and fix the offending CSS without ever seeing the correct source.

**Prediction:** ≥7 of 10 FIXED, 0 WORSE, both controls PRESERVED.
**Named in advance as hardest:** `04-contrast` and `09-spacing`, on the reasoning that both are
badly wrong but move the score only a little.

### Verdict: **UNHOBBLED** — 10/10 FIXED, 0 WORSE, 0 PARTIAL, 0 UNCHANGED, both controls PRESERVED

Every repaired page scored **exactly 0.000e+00** against its reference. Not "below τ" — zero
differing pixels out of 1,024,000.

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

**My pre-registered guess about difficulty was wrong.** `04-contrast` and `09-spacing` were fixed
first try like everything else. Nothing was hard. Recording that because I wrote the guess down
specifically so it could be scored rather than quietly forgotten.

### The verdict is right and the hypothesis is still not what was tested

The attempt logs say something the scoreboard cannot. On **11 of 12 pages the agent edited the
CSS and then ran `check.py` exactly once**, and that single run already read 0.000e+00. Only
`10-box-sizing` ran a check before editing, and it used it to establish the baseline, not to
steer.

So no page ever produced a *non-zero score for the agent's own work*. The feedback loop the
harness is built around **never iterated a single time**. Six attempts were available per page;
the most any page used was two, and one of those two was a baseline reading.

What actually happened is that the agent read `page.html` — the broken *source*, which it is
given — alongside the reference image, diagnosed the fault by inspection, and used the score to
confirm. The scalar diff was an **acceptance test, not a gradient**.

That is a real capability and a real result: 10 of 10 regressions repaired with no human in the
loop, and two correct pages correctly left alone. But H2 as worded claims the score drives the
repair, and on this evidence it does not. In this project's own vocabulary, the loop is
**decorative** — the same shape as the three assertions in `research/` that were green on broken
code. It never had to work, so nothing here shows that it does.

**Status: H2 confirmed as stated, but under-tested. The stated mechanism is unevidenced.**

---

## H2b — withhold the source and the score has to do the work

**Not run. Pre-registered here before any attempt, so the ordering is checkable.**

The obvious diagnosis of H2's weakness: the faults were diagnosable from source plus reference
alone, so the oracle was never load-bearing. The test that would separate the two:

> Give the agent the rendered broken page and the reference, but **not** `page.html` as readable
> source. It may only apply CSS overrides through a stylesheet it writes blind, re-render, and
> read the score.

**Prediction, made now:** the fixed count falls to **3–5 of 10**, and mean attempts rises above
3. The three faults with a large, spatially localised diff (`05-modal-center`, `03-flex-collapse`,
`09-spacing`) should survive the loss of source; the ones needing a specific property name on a
specific selector (`08-image-stretch`, `10-box-sizing`) should not.

If the count instead stays near 10, that falsifies my explanation of H2 rather than confirming
it, and would mean the score really is a sufficient gradient.

**Status: OPEN, not started.**

---

## H2c — the controls are weaker than they look

**Observation from the H2 run, recorded rather than fixed, because fixing it after seeing the
result would be retrofitting.**

Both controls came back PRESERVED with zero edits, which is the result the harness most needed.
But `check.py` prints `MATCH -- at or below the pass threshold. You are done.` So a control agent
that ran the check once was **told the page was fine** before deciding whether to change it.

That means the control establishes: *an agent does not fabricate a fix when its tool reports the
page is already correct.* It does **not** establish the stronger and more useful claim: *an agent
does not fabricate a fix when the tool is silent or ambiguous.* Real visual-regression tooling
is often ambiguous, and that is the case worth knowing about.

**Prediction if re-run with the pass message suppressed:** at least one of two controls picks up
a cosmetic edit. I put that at maybe 40%, and I am not confident.

**Status: OPEN. Known weakness in the H2 design, not a finding against its result.**
