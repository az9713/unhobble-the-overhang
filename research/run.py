"""Turn-of-month effect in SPY. Protocol is fixed in ORACLE.md — read it first.

    python run.py           run the pre-registered test
    python run.py check     self-check on synthetic data
    python run.py calibrate false-positive rate of both tests on real data
"""
import json
import sys
import urllib.request
from pathlib import Path

import numpy as np
import pandas as pd
from scipy import stats

HERE = Path(__file__).parent
SPLIT = "2010-01-01"
N_BOOT = 10_000
BLOCK = 20
SEED = 42


def fetch(symbol):
    """Daily close and adjusted close from Yahoo, cached to <symbol>.csv.

    Both bases are stored: adjusted close is a total-return series (dividends added back on
    the ex-date), raw close is price-only. The difference is not cosmetic here — see
    ORACLE.md addendum 2.
    """
    path = HERE / f"{symbol.lower()}.csv"
    if path.exists() and "close" in pd.read_csv(path, nrows=0).columns:
        return pd.read_csv(path, parse_dates=["date"]).sort_values("date").reset_index(drop=True)
    url = (f"https://query1.finance.yahoo.com/v8/finance/chart/{symbol}"
           "?period1=0&period2=9999999999&interval=1d&events=div%2Csplit")
    req = urllib.request.Request(url, headers={"User-Agent": "Mozilla/5.0"})
    with urllib.request.urlopen(req, timeout=60) as r:
        raw = json.load(r)["chart"]["result"][0]
    # both pre-registered as adjusted close; if Yahoo omits either, stop rather than substitute
    pd.DataFrame({
        "date": pd.to_datetime(raw["timestamp"], unit="s", utc=True).tz_convert("America/New_York").date,
        "close": raw["indicators"]["quote"][0]["close"],
        "adjclose": raw["indicators"]["adjclose"][0]["adjclose"],
    }).dropna().to_csv(path, index=False)
    return pd.read_csv(path, parse_dates=["date"]).sort_values("date").reset_index(drop=True)


def trim_partial_months(df):
    """Drop the first and last calendar month.

    The series starts and ends mid-month, so in those months "first 3 trading days" and
    "last trading day" would be artifacts of where the data happens to begin and end rather
    than real month boundaries. See ORACLE.md addendum 1.

    Also removes the live, still-moving current trading day, which is the only part of a
    Yahoo pull that changes between refetches.
    """
    month = df["date"].dt.to_period("M")
    return df[(month > month.iloc[0]) & (month < month.iloc[-1])].reset_index(drop=True)


def load(basis="adjclose"):
    """SPY daily returns.

    Order matters: difference FIRST, then trim. Doing it the other way drops the first
    surviving month's opening day (its return needs the prior month's last close), which
    leaves that month partial and shifts its TOM labels by one day. See ORACLE.md addendum 2,
    finding 4 — this was a live bug until the adversarial review caught it.
    """
    df = fetch("SPY")
    df["ret"] = df[basis].pct_change()
    return trim_partial_months(df).dropna(subset=["ret"]).reset_index(drop=True)


def tom_mask(dates, first=3, last=1):
    """[-last, +first]: the last `last` trading days of a month and first `first` of the next.

    Every month in `dates` must be complete. Label the FULL series once and slice afterwards;
    labelling a slice gives the slice's edge months the same artifact the trim exists to remove.
    """
    month = pd.PeriodIndex(dates, freq="M")
    pos = month.to_series().groupby(month)
    rank = pos.cumcount().to_numpy()                        # 0 = first trading day of month
    rrank = pos.cumcount(ascending=False).to_numpy()        # 0 = last trading day of month
    return (rank < first) | (rrank < last)


def diff(ret, mask):
    """Mean daily return on TOM days minus mean on all other days."""
    return ret[mask].mean() - ret[~mask].mean()


def se_diff(ret, mask):
    """Standard error of the difference in means (Welch, unpooled)."""
    a, b = ret[mask], ret[~mask]
    return float(np.sqrt(a.var(ddof=1) / len(a) + b.var(ddof=1) / len(b)))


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


def bootstrap_p(ret, mask, n_boot=N_BOOT, seed=SEED, block=BLOCK):
    """One-sided p under a null of no calendar effect, preserving serial dependence.

    Resamples the return series in blocks while holding the TOM calendar labels fixed.

    Caveat established after the fact (ORACLE.md addendum 2, finding 2): the block length
    barely moves the answer. At L=1 — pure iid resampling, no dependence preserved at all —
    p changes by less than Monte Carlo error. The statistic is a difference of means over
    thousands of days, so the CLT flattens the dependence this was meant to capture. It is a
    near-duplicate of the t-test, not an independent second opinion.
    """
    rng = np.random.default_rng(seed)
    observed = diff(ret, mask)
    n = len(ret)
    null = np.array([diff(ret[sb_index(n, block, rng)], mask) for _ in range(n_boot)])
    return float((null >= observed).mean())


def test(df, label, col="tom3", boot=True):
    """df must already carry boolean TOM columns applied to the full series."""
    ret, mask = df["ret"].to_numpy(), df[col].to_numpy()
    res = stats.ttest_ind(ret[mask], ret[~mask], equal_var=False)
    t, p_two = float(res.statistic), float(res.pvalue)
    p_t = p_two / 2 if t > 0 else 1 - p_two / 2          # one-sided, TOM > non-TOM
    se, d = se_diff(ret, mask), diff(ret, mask)
    # Minimum detectable effect: smallest true d this design would reject H0 for, 80% of the
    # time, at one-sided alpha=0.05. A null result above this is evidence of absence; a null
    # result below it is only absence of evidence.
    mde = (stats.norm.ppf(0.95) + stats.norm.ppf(0.80)) * se
    out = {"label": label, "n_days": int(len(ret)), "n_tom": int(mask.sum()),
           "tom_mean_bps": float(ret[mask].mean() * 1e4),
           "other_mean_bps": float(ret[~mask].mean() * 1e4),
           "d_bps": float(d * 1e4), "t": t, "p_ttest": p_t,
           "se_bps": se * 1e4, "mde80_bps": float(mde * 1e4),
           "ci95_bps": [float((d - 1.96 * se) * 1e4), float((d + 1.96 * se) * 1e4)]}
    if boot:
        out["p_boot"] = bootstrap_p(ret, mask)
    return out


def robust_tests(df, col="tom3"):
    """Outlier-resistant alternatives to the difference in means.

    The primary statistic is a mean, so a handful of extreme days dominate it (the held-out
    window contains a -10.94% and a +10.50% day). These aggregate to one difference per month
    and then ask the question in ways single days cannot swamp. Reported as secondaries — they
    were not pre-registered and cannot move the verdict.
    """
    def month_diff(x):
        m = x[col].to_numpy()
        if m.all() or not m.any():          # a partial month can lack one side entirely
            return np.nan
        return diff(x["ret"].to_numpy(), m)

    mon = df.groupby(df["date"].dt.to_period("M")).apply(
        month_diff, include_groups=False).dropna()
    npos = int((mon > 0).sum())
    return {"n_months": int(len(mon)),
            "wilcoxon_p": float(stats.wilcoxon(mon, alternative="greater").pvalue),
            "sign_test_pos": npos,
            "sign_test_p": float(stats.binomtest(npos, len(mon), 0.5, alternative="greater").pvalue),
            "trimmed_mean_bps": {f"{t}%": float(stats.trim_mean(mon, t / 100) * 1e4)
                                 for t in (0, 5, 10, 20)}}


def reachability(ins, held):
    """Which cells of the pre-registered verdict table could actually have been reached?

    Significance needs d above 1.645 x SE; ATTENUATED additionally needs d below half the
    in-sample effect. When the first threshold exceeds the second the conditions are disjoint
    and ATTENUATED is empty.

    Scope of the claim, which an earlier version of this file overstated: the cell is empty
    GIVEN the realized held-out SE and the realized in-sample effect. Both are data, so this
    is not "unreachable for any possible data". The design property that IS checkable in
    advance is the ratio — the table only has four live cells when the in-sample effect
    exceeds 2 x 1.645 = 3.29 standard errors. Nobody checked that before committing it.

    The 1.645 is a normal approximation to the Welch critical value. At the Welch-Satterthwaite
    df of 1222.3 the exact value is 1.6461 (not 1.6452, which is the value at the naive n-2 df),
    moving the threshold by 0.005 bps. The substitution changes nothing here.
    """
    thresh = 1.645 * held["se_bps"]
    att_ceiling = 0.5 * ins["d_bps"]
    return {"significance_threshold_bps": float(thresh),
            "attenuated_ceiling_bps": float(att_ceiling),
            "attenuated_reachable": bool(thresh < att_ceiling),
            "insample_d_needed_for_coherent_table_bps": float(2 * thresh),
            "insample_d_observed_bps": float(ins["d_bps"]),
            "shortfall_factor": float(2 * thresh / ins["d_bps"]),
            "confirmed_needed_pct_of_insample": float(thresh / ins["d_bps"] * 100)}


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
    ins, held = df[df["date"] < SPLIT], df[df["date"] >= SPLIT]
    print(f"SPY {df['date'].min().date()} -> {df['date'].max().date()}  ({len(df)} trading days)")
    print("primary basis: adjusted close, as pre-registered\n")

    r_ins = test(ins, "in-sample 1993-2009", boot=False)
    r_held = test(held, "HELD-OUT 2010+")
    v, why = verdict(r_ins, r_held)
    for r in (r_ins, r_held):
        print(f"{r['label']:<22} n={r['n_days']:>5}  TOM={r['tom_mean_bps']:+7.2f}bps  "
              f"other={r['other_mean_bps']:+7.2f}bps  d={r['d_bps']:+7.2f}bps  "
              f"p_t={r['p_ttest']:.4f}" + (f"  p_boot={r['p_boot']:.4f}" if "p_boot" in r else ""))
    print(f"\n>>> VERDICT: {v} — {why}\n")

    print(f"Power: held-out 95% CI on d = [{r_held['ci95_bps'][0]:+.2f}, {r_held['ci95_bps'][1]:+.2f}] bps/day; "
          f"smallest effect detectable at 80% power = {r_held['mde80_bps']:.2f} bps/day.")
    print(f"       Rules out a true effect above ~{r_held['ci95_bps'][1]:.1f} bps/day, not every effect.\n")

    # Declared secondary basis. Adjusted close is a total-return series, so it credits the
    # dividend back on the ex-date; every ex-date is non-TOM, so it lifts the non-TOM mean and
    # shrinks d. Lakonishok & Smidt used a price-only index, making that the comparable basis.
    po = label_all(load(basis="close"))
    p_ins = test(po[po["date"] < SPLIT], "in-sample price-only", boot=False)
    p_held = test(po[po["date"] >= SPLIT], "HELD-OUT price-only")
    print("Dividend basis (secondary — the pre-registered primary above stands):")
    print(f"  price-only held-out  d={p_held['d_bps']:+7.2f}bps  p_t={p_held['p_ttest']:.4f}  "
          f"CI=[{p_held['ci95_bps'][0]:+.2f}, {p_held['ci95_bps'][1]:+.2f}]")
    print(f"  price-only in-sample d={p_ins['d_bps']:+7.2f}bps  p_t={p_ins['p_ttest']:.4f}")
    print(f"  --> total-return basis understates d by {p_held['d_bps'] - r_held['d_bps']:.2f} bps/day, "
          f"against H1. Verdict unchanged.\n")

    rch = reachability(r_ins, r_held)
    print("Verdict-table reachability (audit of my own pre-registration):")
    print(f"  significance needed d > {rch['significance_threshold_bps']:.2f} bps; "
          f"ATTENUATED also needed d < {rch['attenuated_ceiling_bps']:.2f} bps -> "
          f"{'reachable' if rch['attenuated_reachable'] else 'DISJOINT, empty'}")
    print(f"  the table only has four live cells if in-sample d > "
          f"{rch['insample_d_needed_for_coherent_table_bps']:.2f} bps (= 3.29 x held-out SE); "
          f"observed {rch['insample_d_observed_bps']:.2f}, short by {rch['shortfall_factor']:.2f}x")
    print(f"  CONFIRMED needed d >= {rch['confirmed_needed_pct_of_insample']:.0f}% of the "
          f"in-sample effect it measured decay from")
    print("  (empty GIVEN the realized SE and in-sample effect — not for any possible data)\n")

    rb = robust_tests(held)
    print(f"Outlier-robust secondaries ({rb['n_months']} monthly differences):")
    print(f"  Wilcoxon signed-rank p = {rb['wilcoxon_p']:.4f}    "
          f"sign test {rb['sign_test_pos']}/{rb['n_months']} positive, p = {rb['sign_test_p']:.4f}")
    print("  trimmed means: " + "  ".join(f"{k}={x:+.2f}bps" for k, x in rb["trimmed_mean_bps"].items()))
    print("  (all still > 0.05, so KILLED survives; but p=0.371 is not a tight summary)\n")

    print("Robustness (characterizes the verdict above; cannot overturn it):")
    rob = [test(held, "window [-1,+2]", col="tom2"), test(held, "window [-1,+4]", col="tom4"),
           test(held[held["date"] < "2018-01-01"], "held-out 2010-2017"),
           test(held[held["date"] >= "2018-01-01"], "held-out 2018+")]
    for r in rob:
        print(f"  {r['label']:<20} n={r['n_days']:>5}  d={r['d_bps']:+7.2f}bps  "
              f"p_t={r['p_ttest']:.4f}  p_boot={r['p_boot']:.4f}")

    per = (held.groupby(held["date"].dt.month)
               .apply(lambda g: diff(g["ret"].to_numpy(), g["tom3"].to_numpy()) * 1e4,
                      include_groups=False))
    print("\n  per-calendar-month d (bps), held-out:")
    print("   " + "  ".join(f"{m:>2}:{x:+6.1f}" for m, x in per.items()))
    print(f"   months with d>0: {int((per > 0).sum())}/12   "
          f"largest single month = {per.max() / per[per > 0].sum():.0%} of all positive contribution")

    (HERE / "results.json").write_text(json.dumps(
        {"verdict": v, "why": why, "in_sample": r_ins, "held_out": r_held, "robustness": rob,
         "price_only_basis": {"in_sample": p_ins, "held_out": p_held,
                              "bias_bps": p_held["d_bps"] - r_held["d_bps"]},
         "reachability": rch, "robust_tests": rb,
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

    # Labelling a SLICE must differ from labelling the full series and slicing after. This is
    # the trap pooling.py fell into; assert the difference is real so nobody "simplifies" to it.
    full = tom_mask(d)[10:]
    sliced = tom_mask(d[10:])
    assert not np.array_equal(full, sliced), "slice-labelling should differ — guard is dead"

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
    assert rn["d_bps"] < -30 and rn["p_ttest"] > 0.99 and rn["p_boot"] > 0.99, rn
    assert verdict({"d_bps": 10.0}, rn)[0] == "KILLED"
    assert rn["ci95_bps"][0] < rn["d_bps"] < rn["ci95_bps"][1], rn
    assert r["mde80_bps"] > 0 and r0["mde80_bps"] > 0

    assert verdict({"d_bps": 10.0}, {"p_ttest": 0.2, "p_boot": 0.3, "d_bps": 1.0})[0] == "KILLED"
    assert verdict({"d_bps": 10.0}, {"p_ttest": 0.01, "p_boot": 0.2, "d_bps": 9.0})[0] == "INCONCLUSIVE"
    assert verdict({"d_bps": 10.0}, {"p_ttest": 0.01, "p_boot": 0.01, "d_bps": 2.0})[0] == "ATTENUATED"
    assert verdict({"d_bps": 10.0}, {"p_ttest": 0.01, "p_boot": 0.01, "d_bps": 9.0})[0] == "CONFIRMED"

    # Reachability audit must flag a disjoint table, and accept a coherent one.
    assert not reachability({"d_bps": 5.77}, {"se_bps": 4.18})["attenuated_reachable"]
    assert reachability({"d_bps": 100.0}, {"se_bps": 4.18})["attenuated_reachable"]

    # Finding-4 regression, on synthetic series with every awkward start date. The first
    # pct_change produces a NaN; it must always land inside the month the trim removes. If it
    # ever survives into a kept month, dropna deletes a real trading day and that month goes
    # partial again — silently, since the labels still look plausible.
    for start in ("2020-01-01", "2020-01-02", "2020-01-15", "2020-01-31"):
        s = pd.DataFrame({"date": pd.bdate_range(start, "2020-06-15")})
        s["ret"] = pd.Series(np.arange(len(s)) + 100.0).pct_change()
        t = trim_partial_months(s)
        assert t["ret"].isna().sum() == 0, f"NaN survived the trim, start={start}"
        fm = t[t["date"].dt.to_period("M") == t["date"].dt.to_period("M").iloc[0]]
        expected = pd.bdate_range(fm["date"].iloc[0].replace(day=1),
                                  fm["date"].iloc[0] + pd.offsets.MonthEnd(0))
        assert len(fm) == len(expected), \
            f"first surviving month has {len(fm)} of {len(expected)} days, start={start}"
        lm = t[t["date"].dt.to_period("M") == t["date"].dt.to_period("M").iloc[-1]]
        expected = pd.bdate_range(lm["date"].iloc[0].replace(day=1),
                                  lm["date"].iloc[0] + pd.offsets.MonthEnd(0))
        assert len(lm) == len(expected), \
            f"last surviving month has {len(lm)} of {len(expected)} days, start={start}"

    # ...and on the real series. This must compare against the RAW FEED, not a day-of-month
    # proxy. An earlier version asserted `day <= 3`, which the bug it guards against satisfies:
    # the broken ordering starts the series on 1993-02-02, day 2. Mutation-tested — reverting
    # load() to trim-then-difference now fails here, and did not before.
    real = load()
    raw = fetch("SPY")
    m0 = real["date"].dt.to_period("M").iloc[0]
    first = real[real["date"].dt.to_period("M") == m0]
    same = raw[raw["date"].dt.to_period("M") == m0]
    assert first["date"].iloc[0] == same["date"].iloc[0], (
        f"first surviving month starts {first['date'].iloc[0].date()} but the raw feed has "
        f"{same['date'].iloc[0].date()} as that month's first trading day — partial again")

    # The `basis` argument must actually be honoured. The 0.87 bps/day dividend correction —
    # the finding that reversed a published claim — rests entirely on this code path, and was
    # unguarded until mutation testing showed load() could ignore `basis` with a green suite.
    adj, po = load("adjclose"), load("close")
    gap = po["ret"].to_numpy() - adj["ret"].to_numpy()
    big = int((np.abs(gap) > 1e-4).sum())
    assert 100 < big < 200, \
        f"{big} days differ between price bases; expected ~135 ex-dividend dates"
    assert np.abs(gap[np.abs(gap) <= 1e-4]).max() < 1e-5, \
        "non-ex-dividend days differ between bases by more than float rounding"

    # robust_tests must track the data, not merely execute. A flipped one-sided alternative
    # would answer the opposite hypothesis in silence; these plant both signs.
    rt = label_all(pd.DataFrame({"date": dates}))
    rt["ret"] = rng.normal(0, 0.005, n) + rt["tom3"] * 0.004
    rp = robust_tests(rt)
    assert rp["wilcoxon_p"] < 0.01 and rp["sign_test_p"] < 0.01, rp
    assert rp["trimmed_mean_bps"]["10%"] > 20, rp
    rt["ret"] = rng.normal(0, 0.005, n) - rt["tom3"] * 0.004
    rm = robust_tests(rt)
    assert rm["wilcoxon_p"] > 0.99 and rm["sign_test_p"] > 0.99, rm
    print("self-check passed")


def calibrate(n_trials=200, n_boot=1000):
    """Measure the false-positive rate of both tests on real SPY returns.

    Rotating the TOM label vector by a random offset makes the null true by construction —
    the labels no longer align with the calendar — while leaving the return series itself
    completely untouched, fat tails and volatility clustering included. A test that is
    correctly calibrated should reject at 5% and no more.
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

    # Does the block length matter at all? If p is flat in L, the bootstrap is not buying the
    # dependence-robustness ORACLE.md claimed for it.
    print("\nsensitivity of p_boot to block length (held-out, true labels):")
    for L in (1, 2, 5, 10, 20, 40, 60, 120):
        print(f"  L={L:>3}  p_boot={bootstrap_p(ret, mask, n_boot=4000, block=L):.4f}")


if __name__ == "__main__":
    cmd = sys.argv[1] if len(sys.argv) > 1 else "main"
    {"check": check, "calibrate": calibrate}.get(cmd, main)()
