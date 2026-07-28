"""Turn-of-month effect in SPY. Protocol is fixed in ORACLE.md — read it first.

    python run.py         run the pre-registered test
    python run.py check   run the self-check on synthetic data
"""
import json
import sys
import urllib.request
from pathlib import Path

import numpy as np
import pandas as pd
from scipy import stats

HERE = Path(__file__).parent
CSV = HERE / "spy.csv"
SPLIT = "2010-01-01"
N_BOOT = 10_000
BLOCK = 20
SEED = 42


def fetch(symbol):
    """Daily adjusted close from Yahoo, cached to <symbol>.csv so reruns are byte-identical."""
    path = HERE / f"{symbol.lower()}.csv"
    if not path.exists():
        url = (f"https://query1.finance.yahoo.com/v8/finance/chart/{symbol}"
               "?period1=0&period2=9999999999&interval=1d&events=div%2Csplit")
        req = urllib.request.Request(url, headers={"User-Agent": "Mozilla/5.0"})
        with urllib.request.urlopen(req, timeout=60) as r:
            raw = json.load(r)["chart"]["result"][0]
        # pre-registered as adjusted close; if Yahoo omits it, stop rather than substitute
        adj = raw["indicators"]["adjclose"][0]["adjclose"]
        pd.DataFrame({
            "date": pd.to_datetime(raw["timestamp"], unit="s", utc=True).tz_convert("America/New_York").date,
            "adjclose": adj,
        }).dropna().to_csv(path, index=False)
    return pd.read_csv(path, parse_dates=["date"]).sort_values("date").reset_index(drop=True)


def trim_partial_months(df):
    """Drop the first and last calendar month.

    The series starts and ends mid-month, so in those months "first 3 trading days" and
    "last trading day" would be artifacts of where the data happens to begin and end rather
    than real month boundaries. See ORACLE.md addendum 1. Costs ~40 of ~8400 days.
    """
    month = df["date"].dt.to_period("M")
    return df[(month > month.iloc[0]) & (month < month.iloc[-1])].reset_index(drop=True)


def load():
    """SPY daily returns — the H1 dataset."""
    df = trim_partial_months(fetch("SPY"))
    df["ret"] = df["adjclose"].pct_change()
    return df.dropna(subset=["ret"]).reset_index(drop=True)


def tom_mask(dates, first=3, last=1):
    """[-last, +first]: the last `last` trading days of a month and first `first` of the next.

    Assumes every month in `dates` is complete — load() guarantees this by trimming the
    partial boundary months. Callers must label the full series once and slice afterwards,
    never label a slice, or the slice's edge months get the same artifact.
    """
    month = pd.PeriodIndex(dates, freq="M")
    pos = month.to_series().groupby(month)
    rank = pos.cumcount().to_numpy()                        # 0 = first trading day of month
    rrank = pos.cumcount(ascending=False).to_numpy()        # 0 = last trading day of month
    return (rank < first) | (rrank < last)


def diff(ret, mask):
    """Mean daily return on TOM days minus mean on all other days."""
    return ret[mask].mean() - ret[~mask].mean()


def sb_index(n, L, rng):
    """Stationary bootstrap (Politis & Romano) — geometric blocks, mean length L, wrapping."""
    lens = rng.geometric(1.0 / L, size=int(n / L * 3) + 100)
    cl = np.cumsum(lens)
    assert cl[-1] >= n, "block pool too small"
    k = int(np.searchsorted(cl, n)) + 1
    lens, cl = lens[:k], cl[:k]
    starts = rng.integers(0, n, size=k)
    offs = np.arange(cl[-1]) - np.repeat(cl - lens, lens)
    return ((np.repeat(starts, lens) + offs) % n)[:n]


def bootstrap_p(ret, mask, n_boot=N_BOOT, seed=SEED):
    """One-sided p under a null of no calendar effect, preserving serial dependence.

    Resamples the return series in blocks while holding the TOM calendar labels fixed, so
    volatility clustering and autocorrelation survive into the null but the alignment
    between returns and the calendar does not.
    """
    rng = np.random.default_rng(seed)
    observed = diff(ret, mask)
    n = len(ret)
    null = np.array([diff(ret[sb_index(n, BLOCK, rng)], mask) for _ in range(n_boot)])
    return float((null >= observed).mean())


def se_diff(ret, mask):
    """Standard error of the difference in means (Welch, unpooled)."""
    a, b = ret[mask], ret[~mask]
    return float(np.sqrt(a.var(ddof=1) / len(a) + b.var(ddof=1) / len(b)))


def test(df, label, col="tom3", boot=True):
    """df must already carry boolean TOM columns applied to the full series."""
    ret, mask = df["ret"].to_numpy(), df[col].to_numpy()
    res = stats.ttest_ind(ret[mask], ret[~mask], equal_var=False)
    t, p_two = float(res.statistic), float(res.pvalue)
    p_t = p_two / 2 if t > 0 else 1 - p_two / 2          # one-sided, TOM > non-TOM
    se = se_diff(ret, mask)
    # Minimum detectable effect: smallest true d this design would reject H0 for, 80% of the
    # time, at one-sided alpha=0.05. A null result above this is evidence of absence; a null
    # result below it is only absence of evidence.
    mde = (stats.norm.ppf(0.95) + stats.norm.ppf(0.80)) * se
    out = {"label": label, "n_days": int(len(ret)), "n_tom": int(mask.sum()),
           "tom_mean_bps": float(ret[mask].mean() * 1e4),
           "other_mean_bps": float(ret[~mask].mean() * 1e4),
           "d_bps": float(diff(ret, mask) * 1e4), "t": t, "p_ttest": p_t,
           "se_bps": se * 1e4, "mde80_bps": float(mde * 1e4),
           "ci95_bps": [float((diff(ret, mask) - 1.96 * se) * 1e4),
                        float((diff(ret, mask) + 1.96 * se) * 1e4)]}
    if boot:
        out["p_boot"] = bootstrap_p(ret, mask)
    return out


def verdict(ins, held):
    """Verdict table from ORACLE.md. No branches beyond what was pre-registered."""
    sig_t, sig_b = held["p_ttest"] < 0.05, held["p_boot"] < 0.05
    if sig_t != sig_b:
        return "INCONCLUSIVE", "the two co-primary tests disagree at p<0.05"
    if not sig_t:
        return "KILLED", (f"held-out p={held['p_ttest']:.3f} (t) and {held['p_boot']:.3f} "
                          f"(bootstrap), both >= 0.05")
    retained = held["d_bps"] / ins["d_bps"] if ins["d_bps"] else float("nan")
    if retained < 0.5:
        return "ATTENUATED", f"significant but only {retained:.0%} of the in-sample effect retained"
    return "CONFIRMED", f"significant and {retained:.0%} of the in-sample effect retained"


def label_all(df):
    for f in (2, 3, 4):
        df[f"tom{f}"] = tom_mask(df["date"], first=f)
    return df


def main():
    df = label_all(load())
    ins = df[df["date"] < SPLIT]
    held = df[df["date"] >= SPLIT]
    print(f"SPY {df['date'].min().date()} -> {df['date'].max().date()}  ({len(df)} trading days)\n")

    r_ins = test(ins, "in-sample 1993-2009", boot=False)
    r_held = test(held, "HELD-OUT 2010+")
    v, why = verdict(r_ins, r_held)

    for r in (r_ins, r_held):
        print(f"{r['label']:<22} n={r['n_days']:>5}  TOM={r['tom_mean_bps']:+7.2f}bps  "
              f"other={r['other_mean_bps']:+7.2f}bps  d={r['d_bps']:+7.2f}bps  "
              f"p_t={r['p_ttest']:.4f}" + (f"  p_boot={r['p_boot']:.4f}" if "p_boot" in r else ""))
    print(f"\n>>> VERDICT: {v} — {why}\n")

    # How much absence of evidence is evidence of absence?
    print(f"Power: held-out 95% CI on d = [{r_held['ci95_bps'][0]:+.2f}, {r_held['ci95_bps'][1]:+.2f}] bps/day; "
          f"smallest effect detectable at 80% power = {r_held['mde80_bps']:.2f} bps/day.")
    print(f"       So the data rule out a true effect above ~{r_held['ci95_bps'][1]:.1f} bps/day "
          f"({r_held['ci95_bps'][1] * 252 / 100:.1f}% a year if it applied to every day), "
          f"not every effect.\n")

    print("Robustness (characterizes the verdict above; cannot overturn it):")
    rob = [test(held, "window [-1,+2]", col="tom2"), test(held, "window [-1,+4]", col="tom4"),
           test(held[held["date"] < "2018-01-01"], "held-out 2010-2017"),
           test(held[held["date"] >= "2018-01-01"], "held-out 2018+")]
    for r in rob:
        print(f"  {r['label']:<20} n={r['n_days']:>5}  d={r['d_bps']:+7.2f}bps  "
              f"p_t={r['p_ttest']:.4f}  p_boot={r['p_boot']:.4f}")

    per = (held.groupby(held["date"].dt.month)
               .apply(lambda g: (g.ret[g.tom3].mean() - g.ret[~g.tom3].mean()) * 1e4,
                      include_groups=False))
    print("\n  per-calendar-month d (bps), held-out:")
    print("   " + "  ".join(f"{m:>2}:{x:+6.1f}" for m, x in per.items()))
    print(f"   months with d>0: {int((per > 0).sum())}/12   "
          f"largest single month = {per.max() / per[per > 0].sum():.0%} of all positive contribution")

    (HERE / "results.json").write_text(json.dumps(
        {"verdict": v, "why": why, "in_sample": r_ins, "held_out": r_held, "robustness": rob,
         "per_month_d_bps": {int(k): float(x) for k, x in per.items()},
         "data_range": [str(df["date"].min().date()), str(df["date"].max().date())]}, indent=2))
    print("\nwrote results.json")


def check():
    """Self-check on synthetic data where the right answer is known by construction."""
    d = pd.bdate_range("2020-01-01", "2020-03-31")
    m = tom_mask(d)
    # 3 complete months x (3 first + 1 last), no overlap since every month has > 4 trading days
    assert m.sum() == 12, m.sum()
    assert list(pd.DatetimeIndex(d[m][:4]).strftime("%Y-%m-%d")) == \
        ["2020-01-01", "2020-01-02", "2020-01-03", "2020-01-31"], d[m][:4]
    mid = list(d).index(pd.Timestamp("2020-01-15"))
    assert not m[mid], "mid-month day flagged as TOM"
    assert tom_mask(d, first=2).sum() == 9 < m.sum() < tom_mask(d, first=4).sum() == 15

    rng = np.random.default_rng(0)
    idx = sb_index(4000, 20, rng)
    assert len(idx) == 4000 and idx.min() >= 0 and idx.max() < 4000
    assert (np.diff(idx) == 1).mean() > 0.85, "blocks are not contiguous enough"

    n = 4000
    dates = pd.bdate_range("2000-01-03", periods=n)
    planted = label_all(pd.DataFrame({"date": dates}))
    planted["ret"] = rng.normal(0, 0.01, n) + planted["tom3"] * 0.004
    r = test(planted, "planted +40bps")
    assert r["p_ttest"] < 0.01 and r["p_boot"] < 0.01, r      # must detect a real effect
    assert 30 < r["d_bps"] < 50, r["d_bps"]                   # and recover its size

    pure = label_all(pd.DataFrame({"date": dates}))
    pure["ret"] = rng.normal(0, 0.01, n)
    r0 = test(pure, "no effect")
    assert r0["p_ttest"] > 0.05 and r0["p_boot"] > 0.05, r0   # must not hallucinate one

    # Sign branch: a strongly NEGATIVE effect must give p near 1 on a one-sided TOM > other
    # test, never a small p. Getting this backwards would turn any effect into a "finding".
    neg = label_all(pd.DataFrame({"date": dates}))
    neg["ret"] = rng.normal(0, 0.01, n) - neg["tom3"] * 0.004
    rn = test(neg, "planted -40bps")
    assert rn["d_bps"] < -30, rn["d_bps"]
    assert rn["p_ttest"] > 0.99 and rn["p_boot"] > 0.99, rn
    assert verdict({"d_bps": 10.0}, rn)[0] == "KILLED"

    # CI must bracket the point estimate, and MDE must be positive and scale with noise
    assert rn["ci95_bps"][0] < rn["d_bps"] < rn["ci95_bps"][1], rn
    assert r["mde80_bps"] > 0 and r0["mde80_bps"] > 0

    assert verdict({"d_bps": 10.0}, {"p_ttest": 0.2, "p_boot": 0.3, "d_bps": 1.0})[0] == "KILLED"
    assert verdict({"d_bps": 10.0}, {"p_ttest": 0.01, "p_boot": 0.2, "d_bps": 9.0})[0] == "INCONCLUSIVE"
    assert verdict({"d_bps": 10.0}, {"p_ttest": 0.01, "p_boot": 0.01, "d_bps": 2.0})[0] == "ATTENUATED"
    assert verdict({"d_bps": 10.0}, {"p_ttest": 0.01, "p_boot": 0.01, "d_bps": 9.0})[0] == "CONFIRMED"
    print("self-check passed")


def calibrate(n_trials=200, n_boot=1000):
    """Measure the false-positive rate of both tests on real SPY returns.

    Rotating the TOM label vector by a random offset makes the null true by construction —
    the labels no longer align with the calendar — while leaving the return series itself
    completely untouched, fat tails and volatility clustering included. A test that is
    correctly calibrated should reject at 5% and no more. If it rejects more often, every
    p-value reported by this study is too small and the KILLED verdict is worth less than
    it looks.
    """
    df = label_all(load())
    held = df[df["date"] >= SPLIT]
    ret, mask = held["ret"].to_numpy(), held["tom3"].to_numpy()
    rng = np.random.default_rng(7)
    p_t, p_b = [], []
    for i in range(n_trials):
        rolled = np.roll(mask, int(rng.integers(5, len(mask) - 5)))
        res = stats.ttest_ind(ret[rolled], ret[~rolled], equal_var=False)
        t, two = float(res.statistic), float(res.pvalue)
        p_t.append(two / 2 if t > 0 else 1 - two / 2)
        p_b.append(bootstrap_p(ret, rolled, n_boot=n_boot, seed=1000 + i))
        if (i + 1) % 50 == 0:
            print(f"  {i + 1}/{n_trials}")
    p_t, p_b = np.array(p_t), np.array(p_b)
    print(f"\nfalse-positive rate at alpha=0.05 over {n_trials} rotated-label trials:")
    print(f"  Welch t   {(p_t < 0.05).mean():.3f}   (nominal 0.050)")
    print(f"  bootstrap {(p_b < 0.05).mean():.3f}   (nominal 0.050)")
    print(f"  mean p:  t={p_t.mean():.3f}  boot={p_b.mean():.3f}   (uniform null -> 0.500)")
    ks = stats.kstest(p_b, "uniform")
    print(f"  bootstrap p-values vs uniform: KS={ks.statistic:.3f}, p={ks.pvalue:.3f} "
          f"({'consistent with uniform' if ks.pvalue > 0.05 else 'NOT uniform — miscalibrated'})")


if __name__ == "__main__":
    cmd = sys.argv[1] if len(sys.argv) > 1 else "main"
    {"check": check, "calibrate": calibrate}.get(cmd, main)()
