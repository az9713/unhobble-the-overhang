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

## Known limitations of this design

- Single asset, single market. A result here says nothing about other indices or countries.
- No transaction costs. The test asks "does the pattern exist", not "is it tradeable".
  A confirmed effect of a few basis points per day would likely not survive costs and spread.
- SPY's 1993 inception means the in-sample period is 17 years, shorter than the original
  Lakonishok & Smidt sample, so the in-sample effect size is itself noisily estimated.
