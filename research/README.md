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
| In-sample 1993–2009 | +5.80 bps | 0.113 |
| **Held-out 2010–2026** | **+1.37 bps** | **0.371** |
| Held-out, price-only basis | +2.24 bps | 0.296 |

The pre-registered rule returns **KILLED**. But the honest interpretation is narrower than
"the effect is gone":

> Over 2010–2026, SPY daily returns are consistent with no turn-of-month effect. The data rule
> out an effect larger than **9.6 bps/day** on the pre-registered total-return basis, or
> **10.4 bps/day** on the price-only basis comparable to the original literature. An effect the
> size that literature reports (5–10 bps/day) sits *below* what this design could reliably
> detect on either basis.

Both numbers appear because the bound, not the null, is the finding here — so which price basis
produced it is part of the claim rather than a footnote to it.

The smallest effect detectable at 80% power is **10.38 bps/day**. That number is why the harness
matters: it is the difference between "we disproved it" and "we couldn't have seen it either
way," and nothing in the raw p-value tells you which one you got.

The third row exists because adversarial review caught me getting the dividend argument backwards.
Adjusted close is a *total-return* series — it credits each dividend back on its ex-date — and
since all 135 ex-dates are non-TOM days, that lifts the non-TOM average and shrinks the measured
effect by 0.87 bps/day, against my own hypothesis. I had published the opposite claim. The
pre-registered basis stays primary (switching it after seeing results is the exact manipulation
pre-registration prevents), but price-only is what Lakonishok & Smidt used, so it is the row that
compares like with like.

A follow-up hypothesis (H1b) asked whether pooling more markets fixes the power shortfall.
Pre-registered prediction: no, because equity markets are too correlated. Measured correlation
came in at **0.795** against a predicted 0.7–0.9, and pooling seven international ETFs left the
detection threshold slightly *worse* (11.15 bps/day). The power ceiling is structural.

Two caveats, both from the review. I originally reported the effective sample multiplier as
"measured 1.21×, predicted 1.2–1.4×" — but 1.21× was computed *from* the correlation via the
equicorrelation formula, so it was my prediction restated, not a test of it. The genuinely
measured multiplier is **0.93×**, outside the band I predicted. And "pooling made it worse" is
weighting-dependent: minimum-variance weights help slightly instead of hurting, by 4–7% against
the ~1.8× that would be needed. The structural conclusion holds; the sharp phrasing did not.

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

That said, a table with no discretion can still be a badly built table, and mine was. Adversarial
review showed **two of the four cells were empty**: significance required a difference above
6.87 bps while ATTENUATED simultaneously required one below 2.90 bps, and INCONCLUSIVE required my
two "independent" tests to disagree when they correlate at 0.998.

I then overclaimed *that* finding, and caught it re-reading my own write-up: I said ATTENUATED was
impossible "for any possible data". It isn't. Both thresholds are computed from realized data, so
the cell is empty given the observed numbers. What was checkable in advance is the ratio between
them — the table only has four live cells when the in-sample effect exceeds 3.29 standard errors,
and mine fell short by a factor of 2.37. `run.py` now prints that ratio on every run, because a
four-way commitment that is really a two-way one is worth discovering *before* the data arrives.

**The checks are mutation-tested, because a check nobody has broken on purpose is a guess.**
This paragraph used to claim that every non-trivial function had a check that fails if it breaks.
That claim was false, and the way it was shown to be false is the most useful thing in this
folder.

The reviewer took the code, deliberately reintroduced three bugs, and ran the suite. All three
passed:

| Deliberate bug | Suite said |
|---|---|
| Revert `load()` to the exact ordering that caused the off-by-one | passed |
| Flip the Wilcoxon test to the opposite hypothesis | passed |
| Make `load()` ignore its `basis` argument, zeroing the dividend finding | passed |

The first is the worst: it was guarded by an assertion written *specifically* for that bug. The
assertion checked that the series starts by day 3 of the month — and the buggy version starts on
1993-02-02, day 2, so it sailed through. A proxy that the bug it guards against happens to
satisfy. The third is close behind, since the dividend correction is the finding that made me
reverse a published claim, and it ran on a completely unguarded path.

All three now fail, with messages naming the actual problem — the first compares against the raw
data feed rather than a day-of-month proxy, so it reports "first surviving month starts
1993-02-02 but the raw feed has 1993-02-01". The mutation test is what turned three decorative
assertions into three real ones, and no amount of re-reading them would have done it.

The underlying bug, for the record: trimming partial months *before* differencing deleted the
first surviving month's opening day, making that month partial and shifting its labels, so
1993-02-04 was labelled a turn-of-month day when it is that month's fourth trading day. Fixing
the ordering both removes the false label and recovers the genuine day it had discarded.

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

A reviewer subagent was dispatched with instructions to refute rather than validate, and told that
a review concluding "looks good" is a failed review. It returned six findings that landed and
seven attacks that failed. Every finding was independently reproduced before being accepted; the
full list, including the failures, is in `ORACLE.md` addendum 2.

It was worth it, and specifically it was worth more than my own checking. I had already run a
power analysis, a calibration test, a negative-sign-branch assertion, and a seven-market
replication on data that never touched the discovery asset. The reviewer still found:

- **A published claim of mine that was simply backwards** — the dividend argument above. I had
  written that the attack "cannot land in either direction". It lands, in one direction, against
  my own hypothesis, worth 0.87 bps/day.
- **A live off-by-one at the start of the series**, in the exact class of bug this README had been
  claiming credit for catching.
- **That my two "co-primary" tests were one test reported twice.** They correlate at 0.998, and
  setting the bootstrap's block length to 1 — removing the dependence-handling that was its entire
  justification — changes the answer by less than Monte Carlo noise.
- **That two of my four verdict cells were unreachable**, one of them arithmetically impossible.
- **That "measured 1.21×" in the pooling result was a formula output**, not a measurement. The
  measured value is 0.93×, outside the band I had predicted and claimed to have hit.

The verdict survived all six. Most of the numbers printed around it did not. That asymmetry —
robust conclusion, wrong supporting detail — is the specific failure mode a self-administered
review does not catch, because the author checks the claim he doubts, not the one he is sure of.

**A second pass, aimed at the fixes rather than the original work, found three more.** The
substance held up — it attacked the ordering change and the price-only basis hard and both are
sound — but the layer meant to *keep* them sound did not. All three guards it mutation-tested
were green on broken code, and one of my documents had quietly restated a reviewer finding in
my own favour: `ORACLE.md` said minimum-variance pooling was worse out of sample when it is
6.7% better, while `HYPOTHESES.md` said the opposite. Two of my own documents contradicted each
other, and the wrong one was the version that flattered my conclusion. Both are corrected, and
I re-derived the numbers independently rather than transcribing them.

That is the argument for adversarial review in one line: the second pass found nothing wrong
with the work and three things wrong with my confidence in it.

## Reproducing

```
python run.py check      # self-check on synthetic data, no network
python mutate.py         # break the code on purpose, verify the checks notice
python run.py            # H1  — fetches and caches SPY, ~30s for the bootstrap
python run.py calibrate  # false-positive rate of both tests on real data, ~3 min
python pooling.py        # H1b — fetches 7 more ETFs
```

`mutate.py` reinstates three bugs that were genuinely made here and asserts the suite catches
each one. It exits non-zero if any mutation survives. Run it after touching `run.py` — a
mutation reported GREEN means that guard is decorative, which is exactly the state all three
were in before the second review pass.

Its *failure* path is verified too, not just its success path, since a harness that can only say
"all caught" is worth nothing. Reverting the first guard back to the weak day-of-month proxy
makes it report `GREEN … guard is decorative` and exit 1; and if `run.py` is broken outright it
refuses to proceed rather than reporting three phantom catches, which is the moment a green
result would be most misleading and least earned.

Data is cached to CSV on first run, so every later run is reproducible from identical bytes.
Requires `numpy`, `pandas`, `scipy`.

## Caveats

- One asset class, one market, one effect. Nothing here generalizes to other anomalies.
- No transaction costs. The question was "does the pattern exist", not "is it tradeable" — a
  few-basis-point effect would not survive spread and commission anyway.
- Yahoo adjusted close, taken as given; no independent verification of its dividend and split
  adjustments. Separately from that, using a total-return basis at all biases the result — see
  the dividend correction above.
- **The 53- and 61-year figures are not identified.** They are benchmarked against the in-sample
  estimate of 5.77 bps/day, whose own confidence interval includes zero, so they are a ratio of
  two noisy quantities. They also assume effect size and volatility stay put, which over that
  horizon they would not. Order of magnitude only.
- The primary statistic is outlier-dominated. Rank- and sign-based alternatives agree that the
  effect is not significant (p = 0.170 and 0.114), but they put it closer to the line than
  p = 0.371 suggests, and the bound inherits the same sensitivity.
- Cached price data is stable within the analysis window to about 2×10⁻⁶ in returns (CSV float
  rounding). A refetch changes only the live current trading day — and that day is the one row
  the boundary trim removes, so the cache is stable *by construction* rather than by luck. The
  trim was added for labelling correctness and turns out to earn its keep twice.
