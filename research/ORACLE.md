# Pre-registration — Turn-of-the-month effect in SPY

Written and committed **before** any data was downloaded or inspected. Nothing below may
be edited after the first run; changes go in a new file with a new commit.

## Hypothesis (H1)

The **turn-of-the-month (TOM) effect** — documented by Lakonishok & Smidt (1988) on the Dow,
1897–1986 — still exists in SPY out of sample after 2009.

**TOM window** = the last trading day of month *M* plus the first 3 trading days of month
*M+1*. Four trading days, conventionally written `[-1, +3]`. Every other trading day is
non-TOM.

**H1:** mean daily return during TOM days > mean daily return during non-TOM days.
**H0:** the two means are equal.

## Data

- SPY daily adjusted close, Yahoo Finance chart API, full history from inception (1993-01-29).
- Cached to `spy.csv` on first run so every later run is reproducible from the same bytes.
- Returns = simple close-to-close percent change on adjusted close.
- No winsorizing, no outlier removal, no volatility adjustment, no transaction costs.

## Split

| Period | Range | Role |
|---|---|---|
| In-sample | 1993-01-29 → 2009-12-31 | Measures the effect size the literature would have seen. Establishes the comparison baseline. Not evidence for H1. |
| Held-out | 2010-01-01 → last available date | **The only evidence that counts.** |

The in-sample period is not a "training" set in the fitted-parameter sense — the TOM window
is defined by the 1988 literature, not by anything estimated here. It exists to answer
"how much has the effect decayed?", not "which window works best?".

## Primary test (exactly one)

Welch's unequal-variance t-test, **one-sided** (TOM > non-TOM), on **held-out daily returns only**.

Because daily equity returns are fat-tailed, autocorrelated, and volatility-clustered — which
violates the t-test's assumptions — a **stationary block bootstrap** (10,000 resamples,
expected block length 20 trading days, seed 42) is run alongside it as a pre-registered
co-primary. It resamples blocks of the held-out return series while holding the TOM calendar
labels fixed, giving a null distribution that preserves the serial dependence the t-test ignores.

## Verdicts (fixed in advance)

Let `d` = mean TOM daily return − mean non-TOM daily return.

| Condition | Verdict |
|---|---|
| Held-out one-sided p < 0.05 on **both** tests, and held-out `d` ≥ 50% of in-sample `d` | **CONFIRMED** |
| p < 0.05 on both, but held-out `d` < 50% of in-sample `d` | **ATTENUATED** — real but materially decayed |
| The two tests disagree on p < 0.05 | **INCONCLUSIVE** — method-dependent, not a finding |
| p ≥ 0.05 on both | **KILLED** |

A KILLED verdict is a successful run of this harness, not a failed one.

## Robustness checks

Run only **after** the primary verdict is recorded, and reported whatever the verdict is.
They may not overturn the primary result — they exist to characterize it, and a robustness
check that contradicts the primary is reported as a caveat, never as a rescue.

1. Alternative windows `[-1, +2]` and `[-1, +4]`.
2. Held-out split in half (2010–2017 vs 2018–present) to check stability within the held-out period.
3. Monthly aggregation — is the effect driven by a handful of months?

## What would make me wrong

Recorded in advance so it can't be rationalized later:

- If the primary p ≥ 0.05, H1 is killed for SPY 2010+. I do not get to switch windows,
  add a filter, drop 2020, or move to a different index and call it a save.
- A large `d` with p ≥ 0.05 means noise, not "promising".
- If robustness check 3 shows the effect is one or two months, the effect is those months,
  not a turn-of-the-month effect — reported as a caveat even under CONFIRMED.

## Addendum 1 — boundary months (recorded before the first run on real data)

The self-check on synthetic data exposed a defect in the original protocol. SPY's history
starts mid-January 1993 and ends mid-month at whatever date the data was pulled. In those two
partial months, "the first 3 trading days" and "the last trading day" would be artifacts of
where the file happens to begin and end, not real month boundaries — the final row of the
dataset would be labelled a month-end regardless of the calendar.

**Decision:** drop the first and last calendar month of the series. Costs roughly 40 of about
8,400 trading days and is neutral with respect to H1 — it removes mislabelled days, it does not
select for or against the effect.

Related: TOM labels are now assigned once on the full series and sliced afterwards. Labelling a
slice (in-sample, held-out, or a robustness sub-period) would reintroduce the same artifact at
each slice's edges.

No result had been observed when this was written; only synthetic self-check data had been run.

## Addendum 2 — corrections from adversarial review (recorded AFTER the result)

Unlike Addendum 1, everything here was written **after** the verdict was known. That is a
materially weaker position and the distinction is the point of recording it. None of it changes
the KILLED verdict; all of it changes numbers or claims that were published alongside it.

An adversarial reviewer agent was dispatched with instructions to refute rather than validate.
Six findings landed. All were independently reproduced before being accepted.

**1. The dividend basis biases the result against H1 — my original claim was backwards.**
I had written that dividend timing "cannot land in either direction" because returns used
adjusted close. That reasoning is inverted. Adjusted close is a *total-return* series: it credits
the dividend back on the ex-date. Every one of the 135 ex-dates is a non-TOM day, so the
adjustment systematically lifts the non-TOM mean and *shrinks* the measured effect.

Measured bias: **0.87 bps/day**, which independently matches the value predicted from the
dividend stream alone (0.870 bps/day = total distributions ÷ non-TOM days ÷ mean price). On a
price-only basis the held-out effect is +2.24 bps/day (p = 0.296) rather than +1.37 (p = 0.371),
and the in-sample effect is +6.69 (p = 0.081) rather than +5.80.

This matters for the literature comparison: Lakonishok & Smidt used a price-only Dow index, so
price-only is the comparable basis and the original write-up compared unlike things in the
direction that favoured KILLED. The pre-registered primary remains adjusted close — changing the
primary basis after seeing results is exactly the manipulation this document exists to prevent —
but price-only is now reported alongside it as a declared secondary.

**2. The two "co-primary" tests are one test reported twice.** The bootstrap was justified above
as preserving "the serial dependence the t-test ignores". It does not reach the statistic. Across
block lengths 1 to 120 the p-value spans only 0.360–0.385, and L = 1 — pure iid resampling,
preserving no dependence whatsoever — gives 0.377 against L = 20's 0.360. The bootstrap null is
near-Gaussian and its standard deviation is within 2% of the analytic Welch standard error.

Consequence: **the four-outcome verdict table had two live cells.** Significance required
d > 1.645 × SE = 6.87 bps; ATTENUATED additionally required d < half the in-sample effect =
2.90 bps. Those conditions are disjoint, so ATTENUATED was empty. CONFIRMED required d ≥ 118% of
the in-sample effect it was supposed to measure decay from. INCONCLUSIVE needed two tests that
disagree, and they correlate at 0.998. The table looked like a careful four-way commitment and
functioned as a two-way one.

*Scope correction, caught on re-reading my own write-up of this finding.* I first stated that
ATTENUATED was unreachable "for any possible data". That is an overclaim, and it is my error
rather than the reviewer's. Both thresholds are computed from realized data — the held-out
standard error and the in-sample effect — so the correct statement is that the cell is empty
**given those realized values**. What is genuinely checkable in advance is the ratio between
them: the table only has four live cells when the in-sample effect exceeds 2 × 1.645 = **3.29
standard errors**, here 13.74 bps. The observed in-sample effect was 5.80 bps, short by a factor
of 2.37. I could not have known the SE in advance, but I could have asked "how large would the
in-sample effect need to be for my own table to be coherent?" and did not. (The 1.645 is a normal
approximation. The exact Welch critical value at the Welch–Satterthwaite df of 1222.3 is 1.6461,
giving a threshold of 6.8744 against the approximate 6.8698 — a difference of 0.005 bps, and
ATTENUATED is disjoint from the 2.90 ceiling either way. An earlier version of this sentence
quoted 1.6452, which is the value at the naive n−2 df, in a sentence specifically about the
Welch critical value.)

**3. The remedy for fat tails was diagnosed correctly and then not applied.** This document
identified fat tails as the reason a plain t-test is inadequate, and then chose a bootstrap that
does not address them. The mean-difference statistic remains outlier-dominated. Outlier-resistant
alternatives on 198 monthly differences: Wilcoxon signed-rank p = 0.170, sign test 108/198
positive p = 0.114, and trimmed means rising from +1.34 bps (0% trim) to +3.71 bps (20% trim).
All remain above 0.05, so KILLED survives — but p = 0.371 overstates how settled the question is.

**4. A real off-by-one at the *start* of the series, live until review.** `load()` trimmed
partial months, then differenced, then dropped the resulting NaN — which deleted 1993-02-01, the
first trading day of the first surviving month, leaving February 1993 partial. 1993-02-04 was
being labelled a TOM day when it is that month's fourth trading day. Fixed by differencing
before trimming. In-sample d moves from +5.7727 to +5.7975 bps (p 0.1137 → 0.1127); held-out is
untouched. Economically nil, but Addendum 1 claimed this whole class of defect had been caught
at the end of the series while it was still live at the start.

The bug had two halves and only one was visible at first. Deleting the false label on 1993-02-04
fixes the false *positive*; differencing before trimming additionally recovers 1993-02-01 itself,
which is a genuine TOM day whose return (+0.7112%, computable from the 1993-01-29 close) the old
ordering discarded. So in-sample n rises from 4262 to 4263 — the recovered day — and n_tom stays
exactly 812 = 203 × 4. Verified independently by the reviewer, whose own proposed fix addressed
only the false positive.

**5. `pooling.py` violated Addendum 1 and was correct only by luck.** It sliced to the held-out
window and *then* labelled, which Addendum 1 explicitly forbids. Harmless here only because
2010-01-04 happens to be January 2010's true first trading day. Any other split date would have
silently mislabelled the first month. Fixed, with a self-check assertion guarding it.

**6. "Measured 1.21×" was a formula output presented as a measurement.** Only ρ = 0.795 was
measured. The 1.21× effective-sample multiplier was computed *from* ρ via the equicorrelation
formula. The empirically measured multiplier is 0.93× — outside the predicted 1.2–1.4× band. The
H1b prediction held in substance (pooling does not help) but not in the terms it was stated in,
and the code printed "MDE improved 0.93×", calling a worsening an improvement. Also, the 1/ρ
ceiling assumes equicorrelation, while actual pairwise correlations range 0.653 to 0.937.

**Also noted:** the 53-year and 61-year figures, and H1b's kill criterion, are all benchmarked to
the in-sample estimate of 5.77 bps/day, whose own 95% CI is [−3.59, +15.14] and includes zero.
They are a ratio of two noisy quantities and are not identified. Treat them as illustrative only.

### Attacks that were tried and did not land

Recorded because a review that only lists hits is not a review.

- **COVID inflating the error bars.** Excluding 2020 makes the effect go *negative* (−0.44 bps,
  p = 0.543); excluding February–April 2020 gives +0.82 bps (p = 0.419). The MDE barely moves.
  This document forbids that rescue anyway, and it would have rescued nothing.
- **The t-test being undersized under fat tails** (which would have propped KILLED up). 3,000
  simulations with fat-tailed, volatility-clustered returns and the real mask gave a rejection
  rate of 0.0573 against nominal 0.05, Monte Carlo 95% CI [0.0490, 0.0657]. Correctly sized.
  That interval covers 0.05, so "marginally liberal" is as far as the data support — an earlier
  version of this bullet omitted the interval and overstated the point. It works *against*
  KILLED either way. Independent of the rotation test in `run.py calibrate`, same answer.
- **`sb_index` correctness.** Verified as a correct circular Politis–Romano stationary bootstrap:
  block lengths, truncation, within-block offsets, wrap-around, and a correctly centred null.
- **The one-sided p sign branch.** Correct in both branches, matching scipy's
  `alternative='greater'` to ten decimal places on real data and on a forced-negative case.
- **The TOM mask implementing [−1,+3].** Exact: 198 held-out months × 4 = 792 TOM days, 203
  in-sample months × 4 = 812. Only the single day in finding 4 was wrong.
- **Addendum 1 being post-hoc.** Disproved by timestamps: this file was committed at 06:36:36 and
  `spy.csv` was downloaded at 06:36:53, seventeen seconds later. Every design parameter — the
  split date, both alternative windows, the 2018 break, seed 42, block length 20, 10,000
  resamples — appears in the pre-download commit and matches the code.
- **Better pooling weights rescuing H1b.** Minimum-variance weighting recovers a little but
  nowhere near enough: MDE 10.02 versus SPY's 10.38 with look-ahead bias, and **14.88 versus
  SPY's 15.95 out of sample** (weights fitted on 2010–2017, evaluated on 2018+). The structural
  conclusion survives — a 6.7% gain against the ~1.8× needed — but "pooling hurt" is
  weighting-dependent: with better weights it helps slightly instead of hurting.

  *Corrected on second review.* This bullet previously read "and out of sample it is worse",
  which is false and was false in the direction that flattered my own conclusion. Out of sample
  min-variance beats SPY by the **largest** margin measured anywhere here — the advantage grows
  out of sample rather than reversing. `HYPOTHESES.md` had it right while this file had it wrong,
  so the two documents contradicted each other, and this is the document readers are pointed to
  for the failed attacks. Re-derived independently before correcting: 10.02 / 11.15 / 10.38
  in-sample and 14.88 / 15.23 / 15.95 out of sample, matching the reviewer exactly.
- **The unpaired daily design wasting power.** Pairing within month gives MDE 9.98 versus 10.38,
  about 4%. Irrelevant.

## Known limitations of this design

- Single asset, single market. A result here says nothing about other indices or countries.
- No transaction costs. The test asks "does the pattern exist", not "is it tradeable".
  A confirmed effect of a few basis points per day would likely not survive costs and spread.
- SPY's 1993 inception means the in-sample period is 17 years, shorter than the original
  Lakonishok & Smidt sample, so the in-sample effect size is itself noisily estimated.
