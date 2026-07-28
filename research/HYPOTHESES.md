# Hypothesis tree

Append-only. Each node records its verdict and what it forced next. Written as the
investigation ran, not reconstructed afterwards.

```
H1  TOM effect persists in SPY 2010+                        KILLED (underpowered — see below)
├── H1a      Is the null a false negative?                   ANSWERED — MDE 10.4 bps/day
├── H1a-cal  Are the p-values themselves calibrated?         ANSWERED — yes, ~5% as nominal
├── H1a-div  Could dividend timing contaminate it?           REVERSED by review — biases against H1
├── H1a-boot Was the bootstrap a genuine second test?        NO — near-duplicate of the t-test
├── H1a-robust Does the fat-tail remedy address fat tails?   NO — robust tests agree anyway
└── H1b      Can pooling correlated markets fix the power?   KILLED — ceiling is structural
```

**Conclusion of the investigation:** over 2010–2026, SPY shows no detectable turn-of-month
effect. On the pre-registered adjusted-close basis the data rule out an effect above about
9.6 bps/day; on the price-only basis comparable to the original literature, about 10.4 bps/day.
An effect the size the literature reports (5–10 bps/day) sits below what this design could
detect, and H1b establishes that pooling correlated equity markets does not fix that. The honest
finding is a bound, not a refutation.

**A second review pass, aimed at the fixes rather than the original work, found three more
problems — none in the analysis, all in the layer meant to protect it.** Three self-check guards
were mutation-tested and all three passed on deliberately broken code, including the one written
specifically to catch the off-by-one and the path carrying the dividend correction. And this
file disagreed with `ORACLE.md` about whether minimum-variance pooling helps out of sample; this
file was right, `ORACLE.md` was wrong, and it was wrong in the direction that flattered the
conclusion. All fixed; `mutate.py` now enforces the guards.

**Six of these nodes exist because an adversarial reviewer attacked the first one.** One of my
published claims (H1a-div) was reversed outright, two were sharpened into worse news for my own
design (H1a-boot, and the reachability finding under H1), and one live off-by-one was found. The
verdict survived every attack; several of the numbers around it did not. Full findings, including
the seven attacks that failed, are in `ORACLE.md` addendum 2.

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

**The in-sample period was not significant either** (d = +5.80 bps, p = 0.113). This is a design
flaw, discovered on running rather than anticipated: the "how much has it decayed" comparison in
`ORACLE.md` assumed the in-sample period would establish a real effect to decay *from*. It did not.

I originally wrote that CONFIRMED and ATTENUATED "could not have been reached meaningfully".
Adversarial review showed the true statement is sharper and worse — **ATTENUATED was empty**:

- significance required d > 1.645 × SE = **6.87 bps**
- ATTENUATED additionally required d < half the in-sample effect = **2.90 bps**

Those conditions are disjoint. And CONFIRMED required d ≥ 6.87 bps, which is **118%** of the
in-sample effect it was meant to measure decay from. INCONCLUSIVE required the two co-primary
tests to disagree, and they correlate at 0.998 (see H1a-boot). The table advertised four outcomes
and offered two: CONFIRMED and KILLED. `run.py` now prints this reachability audit on every run.

**Scope correction (my error, not the reviewer's).** My first write-up of this said ATTENUATED was
unreachable "for any possible data". It isn't — both thresholds come from realized data, so the
cell is empty *given* the observed held-out SE and in-sample effect. The part that was genuinely
checkable in advance is the ratio: the table has four live cells only when the in-sample effect
exceeds **3.29 standard errors** (13.74 bps here). Observed: 5.80 bps, short by 2.37×. I could not
have known the SE beforehand, but I could have asked what in-sample effect would make my own
table coherent, and I did not ask.

None of this changes the KILLED verdict, which depends only on the held-out p-values.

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

**This node was wrong when first written, and adversarial review reversed it.** The original
text is preserved below the correction because the error is more instructive than the fix.

The clustering half was right: all **135** ex-dividend dates fall between the **15th and 21st**
of the month — SPY distributes on the third Friday of March, June, September and December — and
**zero** fall inside a TOM window under any of the three window definitions.

The conclusion drawn from it was backwards. I wrote that adjusted close "already removes the
drop", so the attack "cannot land in either direction". In fact adjusted close is a *total-return*
series: it credits the dividend **back** on the ex-date. Because 100% of ex-dates are non-TOM,
that systematically raises the non-TOM mean and **shrinks the measured effect**. Using adjusted
close does not neutralize dividends — it introduces a directional bias against H1.

| Basis | Held-out d | p | In-sample d | p |
|---|---|---|---|---|
| Adjusted close (pre-registered primary) | +1.37 bps | 0.371 | +5.80 bps | 0.113 |
| Price-only (what Lakonishok & Smidt used) | **+2.24 bps** | 0.296 | **+6.69 bps** | 0.081 |

Measured bias **0.87 bps/day**, matching the 0.870 bps/day predicted from the dividend stream
alone (total distributions ÷ non-TOM days ÷ mean price) — two independent routes to the same
number. The held-out effect was understated by 39%.

The verdict does not change: p = 0.296 is still above 0.05. The pre-registered primary stays on
adjusted close, because switching basis after seeing the result is precisely the manipulation the
pre-registration exists to prevent. But price-only is the basis comparable to the literature, and
the original write-up compared unlike things in the direction that favoured its own conclusion.

## H1a-boot — Was the second "co-primary" test actually a second test?

No. Adversarial review established that the stationary bootstrap is a near-duplicate of the
t-test, not an independent check on it.

`ORACLE.md` justified the bootstrap as preserving "the serial dependence the t-test ignores". It
does preserve that dependence in the resampled series — but the dependence never reaches the
statistic. Sweeping the block length from 1 to 120 moves p only between 0.360 and 0.385, and
**L = 1 — pure iid resampling, preserving no dependence at all — gives 0.377** against L = 20's
0.360, a difference inside Monte Carlo error. The bootstrap null is near-Gaussian (skew 0.008,
excess kurtosis 0.069) with a standard deviation within 2% of the analytic Welch standard error.
Across 300 independent simulated series the two p-values correlate at **0.998**.

The reason is the Central Limit Theorem: the statistic is a difference of means over thousands of
days, which flattens exactly the dependence the bootstrap was chosen to respect. Requiring both
tests to agree was therefore not the safeguard it appeared to be. `run.py calibrate` now prints
the block-length sweep so this is visible rather than assumed.

## H1a-robust — Does the fat-tail problem actually get addressed?

`ORACLE.md` diagnosed fat tails correctly and then chose a remedy that does not treat them. The
mean-difference statistic stays outlier-dominated; the held-out window contains a −10.94% and a
+10.50% day. Aggregating to one difference per month and using rank- and sign-based tests:

| Test on 198 monthly differences | Result |
|---|---|
| Wilcoxon signed-rank, one-sided | p = 0.170 |
| Sign test (108/198 positive) | p = 0.114 |
| Trimmed mean of monthly d, 0% / 5% / 10% / 20% | +1.34 / +2.86 / +3.17 / +3.71 bps |

Every one stays above 0.05, so **KILLED survives**. But the trimmed means climbing steadily as
outliers are removed, and p falling from 0.371 to 0.114 under a sign test, both say that
p = 0.371 is not a tight summary of the evidence. The bound in H1a inherits the same outlier
sensitivity.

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

| Quantity | Predicted in advance | Result | |
|---|---|---|---|
| Mean pairwise daily correlation ρ | 0.7 – 0.9 | **0.795** | measured |
| Effective sample multiplier | 1.2 – 1.4× | 1.21× | **derived from ρ, not measured** |
| Effective sample multiplier | 1.2 – 1.4× | **0.93×** | measured — *outside* the predicted band |
| Ceiling as k → ∞ (= 1/ρ) | — | 1.26× | derived, assumes equicorrelation |

**A correction from adversarial review:** the original version of this table reported "measured
1.21×" and called the prediction vindicated. Only ρ was measured. The 1.21× came from plugging
that ρ into `k/(1+(k−1)ρ)` — it is the prediction restated, not a test of it. The genuinely
measured multiplier is 0.93×, which falls *outside* the predicted 1.2–1.4× band. The prediction
held in substance, since pooling did not help, but not in the terms it was stated in.

The 1/ρ ceiling likewise assumes every pair is equally correlated. Actual pairwise correlations
range from 0.653 (EWJ/EWC) to 0.937 (EFA/EWG), standard deviation 0.075, so 1.26× is an
approximation rather than a hard bound.

**Pooling did not merely fail to help, it hurt.** Pooled MDE = 11.15 bps/day against SPY's
10.38, i.e. 0.93×. The diversification gain from ρ = 0.795 is smaller than the volatility
penalty from single-country ETFs being individually more volatile than SPY. Pooled `d` =
+1.21 bps/day, p = 0.394 (t) and 0.385 (bootstrap) — an independent replication of the H1
null on seven markets that never touched the discovery asset.

Detecting a 5.77 bps/day effect at 80% power on this panel would need roughly **61 years** of
daily data — but see the caveat below before quoting that number.

**What this closes:** the power shortfall in H1 is not an artifact of using one ETF, and it is
not fixable by collecting more correlated series. A design that could settle the question needs
a fundamentally different lever — a lower-variance estimator, genuinely uncorrelated markets, or
intraday data — not more of the same.

**Two corrections from adversarial review:**

*"Pooling hurt" is weighting-dependent.* Equal weighting is not optimal. Minimum-variance
weighting recovers a little: MDE 10.02 versus SPY's 10.38, and that is *with* look-ahead bias
from fitting weights on the same data. Genuinely out of sample (weights from 2010–2017 applied to
2018+) it gives 14.88 versus equal-weight's 15.23 and SPY's 15.95. So with better weights pooling
helps slightly rather than hurting — a 4–7% gain against the ~1.8× needed. The structural
conclusion is unaffected; the sharp phrasing "pooling hurt" is not general.

*The year figures are not identified.* The 53-year and 61-year numbers, and this node's kill
criterion, are all benchmarked to the in-sample estimate of 5.77 bps/day, whose own 95% CI is
[−3.59, +15.14] and includes zero. They are a ratio of two noisy quantities. Treat them as
illustrative of the order of magnitude, not as estimates.
