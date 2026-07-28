"""H1b: can pooling correlated markets recover the statistical power H1 lacked?

Protocol pre-registered in HYPOTHESES.md before this was written. Tickers and the kill
criterion were fixed in advance.

    python pooling.py         run H1b
    python pooling.py check   self-check
"""
import json
import sys

import numpy as np
import pandas as pd

from run import HERE, SPLIT, fetch, label_all, test, trim_partial_months

TICKERS = ["EFA", "EEM", "EWJ", "EWG", "EWU", "EWC", "EWA"]   # SPY excluded: discovery asset
TARGET_MDE_BPS = 5.7975        # in-sample point estimate H1 was measured against
# 5.7975 not 5.77: the finding-4 ordering fix recovered 1993-02-01 and moved the in-sample
# estimate. Immaterial to the verdict (61 years either way) but the benchmark should match the
# number the results tables actually print.
CEILING_NOTE = "effective sample multiplier k/(1+(k-1)rho) -> 1/rho as k grows"


def panel():
    """Adjusted-close returns for all tickers on their common trading days.

    Returns the FULL series, unsliced. The caller must label it before slicing to the
    held-out window — labelling a slice re-creates the partial-month artifact that
    ORACLE.md addendum 1 exists to remove. An earlier version sliced here and was correct
    only by luck, because 2010-01-04 happens to be January 2010's true first trading day;
    any other SPLIT would have silently mislabelled the first month.
    """
    wide = None
    for t in TICKERS:
        s = fetch(t)[["date", "adjclose"]].rename(columns={"adjclose": t})
        wide = s if wide is None else wide.merge(s, on="date", how="inner")
    wide = wide.sort_values("date").reset_index(drop=True)
    rets = wide[TICKERS].pct_change()                      # difference first, then trim
    out = pd.concat([wide[["date"]], rets], axis=1)
    return trim_partial_months(out).dropna().reset_index(drop=True)


def mean_pairwise_corr(df):
    c = df[TICKERS].corr().to_numpy()
    return float(c[np.triu_indices_from(c, k=1)].mean())


def main():
    full = label_all(panel())                    # label the full series...
    df = full[full["date"] >= SPLIT].reset_index(drop=True)   # ...then slice
    rho = mean_pairwise_corr(df)
    k = len(TICKERS)
    predicted = k / (1 + (k - 1) * rho)

    # Equal-weighted daily cross-section. Its standard error already embeds the correlation,
    # so the MDE it produces is the real one, not a formula-based approximation.
    ew = label_all(pd.DataFrame({"date": df["date"], "ret": df[TICKERS].mean(axis=1)}))
    r = test(ew, "pooled EW, 2010+")
    spy = json.loads((HERE / "results.json").read_text())["held_out"]

    corr = df[TICKERS].corr().to_numpy()
    off = corr[np.triu_indices_from(corr, k=1)]

    print(f"H1b — pooled {k} ETFs: {', '.join(TICKERS)}")
    print(f"common trading days 2010+: {len(df)}  ({df['date'].min().date()} -> {df['date'].max().date()})\n")
    print(f"MEASURED: mean pairwise daily correlation rho = {rho:.3f} "
          f"(range {off.min():.3f}-{off.max():.3f}, sd {off.std():.3f})")
    print(f"DERIVED from that rho, not measured: {k}/(1+{k - 1}x{rho:.3f}) = {predicted:.2f}x")
    print(f"  the 1/rho = {1 / rho:.2f}x ceiling assumes equicorrelation, which the range above "
          f"shows is only approximate\n")

    print(f"{'SPY alone (H1)':<22} d={spy['d_bps']:+6.2f}bps  MDE80={spy['mde80_bps']:6.2f}bps  p_t={spy['p_ttest']:.4f}")
    print(f"{'pooled EW (H1b)':<22} d={r['d_bps']:+6.2f}bps  MDE80={r['mde80_bps']:6.2f}bps  "
          f"p_t={r['p_ttest']:.4f}  p_boot={r['p_boot']:.4f}")
    gain = spy["mde80_bps"] / r["mde80_bps"]
    word = "improved" if gain > 1 else "WORSENED"
    print(f"\nMEASURED effective multiplier: MDE {word} {gain:.2f}x "
          f"(equivalent to {gain ** 2:.2f}x the sample size)")
    print(f"  note: {gain:.2f}x is the empirical answer; the {predicted:.2f}x above is what the "
          f"equicorrelation formula predicts and is NOT a measurement")

    killed = r["mde80_bps"] > TARGET_MDE_BPS
    v = "KILLED" if killed else "CONFIRMED"
    why = (f"pooled MDE {r['mde80_bps']:.2f} bps/day still exceeds the {TARGET_MDE_BPS} bps/day target — "
           f"the power ceiling is structural, not a sampling oversight"
           if killed else
           f"pooled MDE {r['mde80_bps']:.2f} bps/day clears the {TARGET_MDE_BPS} bps/day target")
    print(f"\n>>> H1b VERDICT: {v} — {why}")

    yrs_needed = (r["mde80_bps"] / TARGET_MDE_BPS) ** 2 * len(df) / 252
    print(f"\nAt this MDE, detecting a {TARGET_MDE_BPS} bps/day effect at 80% power would need "
          f"~{yrs_needed:.0f} years of this panel.")

    (HERE / "results_h1b.json").write_text(json.dumps(
        {"verdict": v, "why": why, "tickers": TICKERS,
         "measured": {"rho": rho, "rho_min": float(off.min()), "rho_max": float(off.max()),
                      "rho_sd": float(off.std()), "effective_multiplier": gain},
         "formula_derived": {"multiplier": predicted, "ceiling": 1 / rho, "note": CEILING_NOTE},
         "pooled": r, "spy_held_out": spy,
         "years_needed_for_target": yrs_needed,
         "target_caveat": ("TARGET_MDE_BPS is the in-sample point estimate, whose own 95% CI "
                           "includes zero; the year figures are a ratio of two noisy quantities "
                           "and are not identified")}, indent=2))
    print("wrote results_h1b.json")


def check():
    """Correlation and pooling arithmetic on data with a known answer."""
    rng = np.random.default_rng(0)
    n, k = 3000, 7
    common = rng.normal(0, 0.01, n)
    # construct series with a known population correlation of 0.5
    cols = {t: common * np.sqrt(0.5) + rng.normal(0, 0.01, n) * np.sqrt(0.5) for t in TICKERS}
    df = pd.DataFrame({"date": pd.bdate_range("2010-01-04", periods=n), **cols})
    rho = mean_pairwise_corr(df)
    assert 0.45 < rho < 0.55, rho

    # equal-weighting k series with correlation rho must cut variance by (1+(k-1)rho)/k
    ew = df[TICKERS].mean(axis=1)
    expected = (1 + (k - 1) * 0.5) / k
    assert 0.9 < (ew.var() / df[TICKERS[0]].var()) / expected < 1.1, ew.var() / df[TICKERS[0]].var()

    # perfectly correlated series must gain nothing at all
    same = pd.DataFrame({t: common for t in TICKERS})
    assert abs(same.mean(axis=1).var() / same[TICKERS[0]].var() - 1) < 1e-9
    print("self-check passed")


if __name__ == "__main__":
    check() if "check" in sys.argv else main()
