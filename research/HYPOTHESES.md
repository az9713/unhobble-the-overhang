# Hypothesis tree

Append-only. Each node records its verdict and what it forced next. Written as the
investigation ran, not reconstructed afterwards.

```
H1  TOM effect persists in SPY 2010+                        KILLED (underpowered — see below)
└── H1a  Is the null a false negative? What could it detect?  ANSWERED — MDE 10.4 bps/day
    └── H1b  Can pooling correlated markets fix the power?    → pre-registered, running
```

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
