# Hypothesis tree

Append-only. Each node records its verdict and what it forced next. Written as the
investigation ran, not reconstructed afterwards.

```
H1  TOM effect persists in SPY 2010+                        KILLED (underpowered — see below)
└── H1a  Is the null a false negative? What could it detect?  ANSWERED — MDE 10.4 bps/day
    └── H1b  Can pooling correlated markets fix the power?    KILLED — ceiling is structural
```

**Conclusion of the investigation:** over 2010–2026, SPY shows no detectable turn-of-month
effect, and the data rule out an effect larger than about 9.6 bps/day. An effect the size the
literature reports (5–10 bps/day) sits below what this design could detect, and H1b establishes
that no amount of pooling correlated equity markets fixes that. The honest finding is a bound,
not a refutation.

---

## H1 — TOM effect persists in SPY out of sample

Protocol: `ORACLE.md`. Implementation: `run.py`. Results: `results.json`.

**Verdict: KILLED.** Held-out 2010+ difference `d` = +1.37 bps/day, one-sided p = 0.371
(Welch t) and 0.361 (stationary block bootstrap). Both co-primary tests agree, neither
reaches 0.05, so the pre-registered table returns KILLED with no discretion available.

Supporting detail, all consistent with noise rather than a decayed effect:

- Alternative windows are weaker still: `[-1,+2]` gives d = +0.25 bps, `[-1,+4]` gives +0.38 bps.
- Both halves of the held-out period are individually insignificant (+1.93 bps for 2010–2017,
  +0.85 bps for 2018+).
- Per calendar month, only 6 of 12 months are positive, and the largest single month accounts
  for 33% of all positive contribution. A real calendar effect should be broad, not concentrated.

**The in-sample period was not significant either** (d = +5.77 bps, p = 0.114). This is a design
flaw, discovered on running rather than anticipated: the "how much has it decayed" comparison in
`ORACLE.md` assumed the in-sample period would establish a real effect to decay *from*. It did
not. The `retained ≥ 50%` clause of the verdict table was therefore never load-bearing, and the
CONFIRMED and ATTENUATED branches could not have been reached meaningfully. This does not change
the KILLED verdict — that branch depends only on the held-out p-values — but it means the design
was weaker than it looked when written.

## H1a — Is the kill a false negative?

The obvious objection to any null result. Answered directly rather than left to the reader.

Held-out 95% confidence interval on `d`: **[−6.81, +9.56] bps/day**. Minimum effect detectable
at 80% power, one-sided α = 0.05: **10.38 bps/day**.

The published TOM effect is roughly 5–10 bps/day. **That sits below this study's detection
threshold.** So the honest reading of H1 is not "the effect does not exist" but:

> Over 2010–2026, SPY daily returns are consistent with no turn-of-month effect, and rule out
> an effect larger than about 9.6 bps/day. An effect of the size the literature reports would
> not have been reliably detected by this design.

Absence of evidence, quantified — not evidence of absence. The kill is correctly derived from
the pre-registered rule; the *interpretation* is what has to be constrained.

Reaching MDE = 5.77 bps (the in-sample point estimate) needs `(10.38/5.77)² ≈ 3.2×` the sample,
about 13,400 trading days, or **roughly 53 years** of daily data. That is longer than SPY has
existed.

## H1a-cal — Are the p-values themselves trustworthy?

Before accepting any verdict, the tests were checked for calibration. `run.py calibrate` rotates
the TOM label vector to a random offset 200 times. This makes the null true by construction while
leaving the actual SPY return series untouched, so any rejection is a false positive by definition.

| Test | False-positive rate at α = 0.05 | Nominal |
|---|---|---|
| Welch t | 0.040 | 0.050 |
| Stationary block bootstrap | 0.045 | 0.050 |

Mean p-value 0.477 (t) and 0.474 (bootstrap) against 0.500 expected under a uniform null.
Bootstrap p-values versus uniform: KS = 0.068, p = 0.300 — consistent with uniform.

Neither test over-rejects. Had they, the reported p-values would have been too small and the
KILLED verdict correspondingly weaker. They did not, so the verdict stands on its own terms.

## H1a-div — Could dividend timing manufacture or mask the effect?

A price series drops by the dividend on the ex-dividend date. If SPY's ex-dividend dates
clustered near month boundaries, they would contaminate the TOM window directly.

They do not. All **135** ex-dividend dates in the sample fall between the **15th and 21st** of
the month — SPY distributes on the third Friday of March, June, September and December — and
**zero** fall inside a TOM window under any of the three window definitions tested. Returns were
computed on adjusted close in any case, which already removes the drop. This attack cannot land
in either direction.

## H1b — Can pooling correlated markets recover the power? (pre-registered, before running)

**Hypothesis:** stacking several developed-market index ETFs over the same 2010+ window raises
effective sample size enough to bring the minimum detectable effect below the literature's
5–10 bps/day.

**Prediction — and I expect this to fail.** Equity index returns are cross-sectionally
correlated at roughly ρ ≈ 0.7–0.9 on a daily basis. Effective sample multiplier for `k` series
with average correlation ρ is `k / (1 + (k−1)ρ)`, which converges to `1/ρ` — a hard ceiling near
1.2–1.4× no matter how many markets are added. If that holds, pooling buys almost nothing and
the power problem is structural, not a sampling oversight.

**Tickers, fixed in advance** (large, liquid, full history back to 2010, SPY excluded because it
was the discovery asset): EFA, EEM, EWJ, EWG, EWU, EWC, EWA.

**Method:** measure ρ empirically rather than assume it. Compute the effective sample multiplier
from the measured correlation, and re-derive the MDE. Significance testing on the pooled series
uses the block bootstrap resampling whole *dates* — keeping each day's full cross-section
together — because resampling ticker-days independently would treat correlated observations as
independent and understate the p-value.

**Kill criterion:** if the pooled MDE does not fall below 5.77 bps/day (the in-sample point
estimate H1 was measured against), H1b is killed and the conclusion is that the power ceiling
is structural — daily index data cannot settle a TOM effect of this size within a 16-year window,
regardless of how many markets are pooled.

### H1b result — KILLED

Implementation: `pooling.py`. Results: `results_h1b.json`. 4,147 common trading days, 2010-01-04
to 2026-06-30.

| Quantity | Predicted in advance | Measured |
|---|---|---|
| Mean pairwise daily correlation ρ | 0.7 – 0.9 | **0.795** |
| Effective sample multiplier | 1.2 – 1.4× | **1.21×** |
| Ceiling as k → ∞ (= 1/ρ) | — | 1.26× |

The prediction held on both the number and the mechanism. Pooling seven markets buys 1.21× the
effective sample — worth 10% off the detection threshold at best — and adding markets beyond
seven cannot exceed 1.26× however many are added, because they all move together.

**Pooling did not merely fail to help, it hurt.** Pooled MDE = 11.15 bps/day against SPY's
10.38, i.e. 0.93×. The diversification gain from ρ = 0.795 is smaller than the volatility
penalty from single-country ETFs being individually more volatile than SPY. Pooled `d` =
+1.21 bps/day, p = 0.394 (t) and 0.385 (bootstrap) — an independent replication of the H1
null on seven markets that never touched the discovery asset.

Detecting a 5.77 bps/day effect at 80% power on this panel would need roughly **61 years** of
daily data.

**What this closes:** the power shortfall in H1 is not an artifact of using one ETF, and it is
not fixable by collecting more correlated series. A design that could settle the question needs
a fundamentally different lever — a lower-variance estimator, genuinely uncorrelated markets, or
intraday data — not more of the same.
