# Unhobbling one overhang: a research harness

This folder is a worked demonstration of the overhang ranked #2 in
[the matrix](https://az9713.github.io/unhobble-the-overhang/claude_product_overhang_matrix.html) —
**Claude Code for scientific research**. The matrix describes it as an agent that *owns an
investigation* rather than answering questions: maintains a hypothesis tree, writes and runs
code, interprets failures, and invites adversarial reviewer agents.

The hobbling it removes is specific. A chat assistant asked "does the turn-of-month effect still
work?" answers from memory, and the answer is unfalsifiable — you cannot tell a recalled fact
from a confident guess. The capability to actually *settle* the question already exists; what's
missing is a product that makes the model commit to a test before it sees the data.

That commitment is the entire harness. It is four files.

## What was tested

The **turn-of-month effect**: the claim, from Lakonishok & Smidt (1988), that stocks earn
abnormally high returns around the turn of each month — specifically on the last trading day of
a month and the first three of the next.

Does it still hold in SPY after 2009?

## Result

**No detectable effect — but the more useful finding is the bound, not the null.**

| | difference in mean daily return | one-sided p |
|---|---|---|
| In-sample 1993–2009 | +5.77 bps | 0.114 |
| **Held-out 2010–2026** | **+1.37 bps** | **0.371** (t) / 0.361 (bootstrap) |

The pre-registered rule returns **KILLED**. But the honest interpretation is narrower than
"the effect is gone":

> Over 2010–2026, SPY daily returns are consistent with no turn-of-month effect, and rule out an
> effect larger than about **9.6 bps/day**. An effect the size the literature reports (5–10 bps/day)
> sits *below* what this design could reliably detect.

The smallest effect detectable at 80% power is **10.38 bps/day**. That number is why the harness
matters: it is the difference between "we disproved it" and "we couldn't have seen it either
way," and nothing in the raw p-value tells you which one you got.

A follow-up hypothesis (H1b) asked whether pooling more markets fixes the power shortfall.
Pre-registered prediction: no, because equity markets are too correlated. Measured correlation
came in at **0.795** against a predicted 0.7–0.9, effective sample multiplier **1.21×** against a
predicted 1.2–1.4×, and pooling seven international ETFs made the detection threshold slightly
*worse* (11.15 bps/day). Settling the question at this effect size would take about **61 years**
of daily data. The power ceiling is structural.

## The harness

| File | Role |
|---|---|
| `ORACLE.md` | Pre-registration. Hypothesis, data, split, the single primary test, and the full verdict table — all written and committed **before any data was downloaded**. |
| `run.py` | The H1 experiment, plus `python run.py check`, a self-check on synthetic data with known answers. |
| `pooling.py` | The H1b follow-up, with its own self-check. |
| `HYPOTHESES.md` | The hypothesis tree. Append-only, written as the investigation ran. |

Four properties do the work:

**The oracle is committed before the data.** `git log` shows the pre-registration commit landing
before the commit that adds the fetch code. That ordering is the only thing separating a
prediction from a story told afterwards, and it is checkable by anyone.

**The verdict table has no discretion in it.** CONFIRMED, ATTENUATED, INCONCLUSIVE, and KILLED
were defined in advance with numeric thresholds, so `verdict()` is a lookup, not a judgement call.
There was no decision left to make once the numbers arrived.

**Every non-trivial function has a check that fails if it breaks.** This is not ceremony. The
self-check caught a real defect before any data was seen: the last month of the series is
incomplete, so its final trading day was being labelled a month-end purely because the file
ended there. It also verifies the one-sided test returns p ≈ 1 rather than p ≈ 0 on a planted
*negative* effect — an inverted sign there would silently convert any effect into a finding.

**The test was checked against itself.** `python run.py calibrate` rotates the turn-of-month
labels to random offsets, which makes the null true by construction while leaving the real return
series — fat tails, volatility clustering and all — completely untouched. Over 200 such trials
the false-positive rate came out at 4.0% for the t-test and 4.5% for the bootstrap against a
nominal 5%, and the bootstrap's p-values were indistinguishable from uniform (KS = 0.068,
p = 0.30). Had either test rejected far more often than 5%, every p-value in this study would
have been too small and the KILLED verdict worth much less than it looks. This is the check that
distinguishes a p-value from a number.

**Failures are recorded, not smoothed over.** `HYPOTHESES.md` states that the in-sample period
was itself insignificant (p = 0.114), which means the "effect decay" comparison in the original
design was built on a baseline that was never established. That is a genuine flaw in my own
protocol, discovered on running it, and it is written down next to the result rather than
quietly dropped.

## On the adversarial review

An adversarial reviewer subagent was dispatched with instructions to refute rather than validate,
and it worked the data-soundness angle — it fetched SPY's raw unadjusted closes and its full
dividend history, which is the right instinct, since a price series drops by the dividend on the
ex-dividend date. It never returned a written report.

So the adversarial pass here is **partly self-administered**, which is a genuine weakness and is
recorded rather than papered over. The attacks were run and are listed in `HYPOTHESES.md` — the
power analysis (H1a), the calibration test (H1a-cal), the dividend check (H1a-div), the negative
sign-branch assertion in `run.py check`, and the H1b replication on seven markets that never
touched the discovery asset. A reviewer with no stake in the result would still be worth more
than an author checking his own work, and that is the honest status of this line.

## Reproducing

```
python run.py check      # self-check on synthetic data, no network
python run.py            # H1  — fetches and caches SPY, ~30s for the bootstrap
python run.py calibrate  # false-positive rate of both tests on real data, ~3 min
python pooling.py        # H1b — fetches 7 more ETFs
```

Data is cached to CSV on first run, so every later run is reproducible from identical bytes.
Requires `numpy`, `pandas`, `scipy`.

## Caveats

- One asset class, one market, one effect. Nothing here generalizes to other anomalies.
- No transaction costs. The question was "does the pattern exist", not "is it tradeable" — a
  few-basis-point effect would not survive spread and commission anyway.
- Yahoo adjusted close, taken as given; no independent verification of its dividend and split
  adjustments.
- The 61-year figure assumes the effect size and volatility stay put, which over 61 years they
  would not.
