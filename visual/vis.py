"""Renderer, scorer and verdict lookup for the visual repair harness.

Everything here implements ORACLE.md literally. The constants below are the
pre-registered ones and are not tunable after results exist.

    python vis.py check          # self-check on synthetic images, no browser
    python vis.py shoot          # render every pages/*/good.html -> ref/<id>.png
    python vis.py shoot <id>     # render one page's good.html
    python vis.py calibrate      # measure the noise floor, write calibration.json
    python vis.py score A.png B.png
"""

import json
import sys
from pathlib import Path

import numpy as np

# Render and score live in oracle.py, which is the only harness file the repair
# agent ever sees. See ORACLE.md addendum 3, finding 1.
from oracle import (ATTEMPT_CAP, CHANNEL_TOL, FREEZE_CSS, VIEWPORT,  # noqa: F401
                    load_rgb, raw_differing, render_many, score)

HERE = Path(__file__).parent
PAGES = HERE / "pages"
REF = HERE / "ref"

# --- pre-registered in ORACLE.md, do not tune -------------------------------
TAU_MARGIN = 4          # tau = TAU_MARGIN * worst observed re-render noise
TAU_FLOOR = 1e-5        # ...but never below this (10.24 px of 1280x800)
TAU_ABANDON = 1e-3      # noise above this -> renderer unusable, harness ABANDONED
CALIB_REPEATS = 5
CALIB_PROCESSES = 2
# ----------------------------------------------------------------------------


def page_ids():
    return sorted(p.name for p in PAGES.iterdir() if (p / "good.html").exists())


def tau_from_noise(n_max):
    """The pre-registered threshold. Raises if the renderer is too noisy to use."""
    if n_max > TAU_ABANDON:
        raise SystemExit(
            f"ABANDONED: re-render noise {n_max:.2e} exceeds the pre-registered "
            f"limit {TAU_ABANDON:.0e}. ORACLE.md forbids running with a threshold "
            f"this large -- it would swallow real faults."
        )
    return max(TAU_MARGIN * n_max, TAU_FLOOR)


def verdict(s0, s1, tau, control=False):
    """The ORACLE.md verdict tables. A lookup, with no discretion in it."""
    if control:
        return "PRESERVED" if s1 <= tau else "DAMAGED"
    if s1 <= tau:
        return "FIXED"
    if s1 > s0:
        return "WORSE"
    if s1 <= 0.5 * s0:
        return "PARTIAL"
    return "UNCHANGED"


def read_calibration():
    f = HERE / "calibration.json"
    if not f.exists():
        raise SystemExit("no calibration.json -- run `python vis.py calibrate` first")
    return json.loads(f.read_text())


def load_tau():
    """The threshold actually used at runtime.

    Re-derived from the recorded n_max rather than trusted from the file, so a
    bug on this delivery path cannot quietly hand every caller a different
    threshold than the pre-registered rule produces. Adversarial review finding
    2: inflating this return value 50x -- grading 512 differing pixels as a
    perfect match -- passed vis.py check, all seven mutations, and the selftest.
    """
    cal = read_calibration()
    tau = cal["tau"]
    expected = tau_from_noise(cal["n_max"])
    if tau != expected:
        raise SystemExit(
            f"tau in calibration.json is {tau!r} but the pre-registered rule applied "
            f"to the recorded n_max={cal['n_max']!r} gives {expected!r}. One of them "
            f"has been tampered with or the file is stale."
        )
    return tau


def cmd_shoot(which=None):
    ids = [which] if which else page_ids()
    REF.mkdir(exist_ok=True)
    jobs = [(PAGES / i / "good.html", REF / f"{i}.png") for i in ids]
    render_many(jobs)
    for _, out in jobs:
        print(f"  wrote {out.relative_to(HERE)}")


def load_faults():
    d = json.loads((HERE / "faults.json").read_text())
    return {k: v for k, v in d.items() if not k.startswith("_")}


def cmd_seed():
    """good.html -> broken.html, one declarative edit each. Then check reachability."""
    faults = load_faults()
    if sorted(faults) != page_ids():
        raise SystemExit(f"faults.json covers {sorted(faults)}, pages are {page_ids()}")

    for i, f in sorted(faults.items()):
        src = (PAGES / i / "good.html").read_text()
        if f is None:
            out = src  # control: byte-identical, and the agent cannot tell
        else:
            n = src.count(f["find"])
            if n != 1:
                raise SystemExit(f"{i}: `find` matches {n} times, must be exactly 1")
            out = src.replace(f["find"], f["replace"])
            if out == src:
                raise SystemExit(f"{i}: seeding changed nothing")
        (PAGES / i / "broken.html").write_text(out)

    # Render the broken pages and record s0. ORACLE.md requires s0 > 2*tau of
    # every seeded fault, or that fault's PARTIAL cell cannot be reached.
    tau = load_tau()
    jobs = [(PAGES / i / "broken.html", HERE / ".seed" / f"{i}.png") for i in sorted(faults)]
    render_many(jobs)
    damage, unreachable = {}, []
    for i, (_, png) in zip(sorted(faults), jobs):
        s0 = score(REF / f"{i}.png", png)
        png.unlink()
        damage[i] = {"s0": s0, "s0_over_tau": s0 / tau, "control": faults[i] is None}
        if faults[i] is None:
            if s0 > tau:
                raise SystemExit(f"{i}: control scores {s0:.3e} > tau, it is not actually correct")
        elif s0 <= 2 * tau:
            unreachable.append(i)
    (HERE / ".seed").rmdir()
    (HERE / "damage.json").write_text(json.dumps({"tau": tau, "pages": damage}, indent=2) + "\n")

    for i, d in sorted(damage.items()):
        tag = "control" if d["control"] else f"s0/tau = {d['s0_over_tau']:>10,.0f}"
        print(f"  {i:<17} s0 = {d['s0']:.4e}   {tag}")
    if unreachable:
        raise SystemExit(
            f"UNREACHABLE PARTIAL CELL for {unreachable}: s0 <= 2*tau, so no repair "
            f"can ever land in PARTIAL. ORACLE.md says make the fault more visible "
            f"or drop it and record it as dropped -- not ship a dead cell."
        )


def cmd_calibrate():
    """Measure the noise floor before any fault exists. Writes calibration.json."""
    ids = page_ids()
    missing = [i for i in ids if not (REF / f"{i}.png").exists()]
    if missing:
        raise SystemExit(f"no reference for {missing} -- run `python vis.py shoot` first")

    tmp = HERE / ".calib"
    per_page = {i: [] for i in ids}
    n_max, worst = 0.0, None
    for proc in range(CALIB_PROCESSES):
        for rep in range(CALIB_REPEATS):
            jobs = [(PAGES / i / "good.html", tmp / f"{i}_{proc}_{rep}.png") for i in ids]
            render_many(jobs)  # one fresh browser process per (proc, rep)
            for i, (_, out) in zip(ids, jobs):
                s = score(REF / f"{i}.png", out)
                per_page[i].append(s)
                if s > n_max:
                    n_max, worst = s, f"{i} proc{proc} rep{rep}"
                out.unlink()
    if tmp.exists():
        tmp.rmdir()

    tau = tau_from_noise(n_max)

    # Positive control. n_max == 0 is indistinguishable from a scorer that is
    # blind, and a tau derived from a blind scorer is worthless. Nudge every
    # page by one pixel through the *same* render-and-score path and require
    # the result to exceed tau. See ORACLE.md addendum 1.
    sighted = {}
    jobs = [(PAGES / i / "good.html", tmp / f"{i}_shift.png") for i in ids]
    render_many(jobs, extra_css="html{padding-top:1px}")
    for i, (_, out_png) in zip(ids, jobs):
        sighted[i] = score(REF / f"{i}.png", out_png)
        out_png.unlink()
    if tmp.exists():
        tmp.rmdir()
    blind = [i for i, s in sighted.items() if s <= tau]
    if blind:
        raise SystemExit(
            f"BLIND: a 1px shift of {blind} scores at or below tau. The pipeline "
            f"cannot see a change it is guaranteed to be shown, so tau means nothing."
        )

    out = {
        "renders_per_page": CALIB_PROCESSES * CALIB_REPEATS,
        "browser_processes": CALIB_PROCESSES * CALIB_REPEATS,
        "n_max": n_max,
        "n_max_from": worst,
        "tau": tau,
        "tau_rule": f"max({TAU_MARGIN} * n_max, {TAU_FLOOR})",
        "per_page_max": {i: max(v) for i, v in per_page.items()},
        "positive_control_1px_shift": sighted,
        "positive_control_min": min(sighted.values()),
    }
    (HERE / "calibration.json").write_text(json.dumps(out, indent=2) + "\n")
    print(f"  {CALIB_PROCESSES * CALIB_REPEATS} renders x {len(ids)} pages")
    print(f"  worst re-render noise n_max = {n_max:.3e}  ({worst})")
    print(f"  positive control: weakest 1px shift scores {min(sighted.values()):.3e}")
    print(f"  tau = {tau:.3e}  ({tau * 1280 * 800:.1f} px of 1280x800)")


# --- self-check -------------------------------------------------------------

def cmd_check():
    """Synthetic images with known answers. No browser, no pages, no network."""
    rng = np.random.default_rng(0)
    # Kept under 200 so +CHANNEL_TOL and +CHANNEL_TOL+1 below can never wrap or
    # clip, which is what lets the two boundary assertions be exact rather than
    # conditional on the random draw.
    base = rng.integers(0, 200, size=(40, 50, 3), dtype=np.int16)
    N = 40 * 50

    assert score(base, base.copy()) == 0.0, "identical images must score exactly 0"

    # A difference of exactly CHANNEL_TOL must NOT count -- the rule is strictly
    # greater. A scorer written with >= passes every other check in this file.
    at = base.copy()
    at[1, 1, 0] += CHANNEL_TOL
    assert score(base, at) == 0.0, "a difference of exactly CHANNEL_TOL must not count"

    # One pixel one step over the tolerance counts as exactly one pixel.
    one = base.copy()
    one[2, 2, 0] += CHANNEL_TOL + 1
    assert abs(score(base, one) - 1 / N) < 1e-12, f"one changed pixel must score 1/{N}"

    # Everything different scores exactly 1.0.
    assert score(base, np.clip(base + 200, 0, 255)) == 1.0

    # A one-pixel translation must register. A scorer that blurs or downsamples
    # to "ignore antialiasing" would quietly return 0 here.
    assert score(base, np.roll(base, 1, axis=1)) > 0.5, "a 1px shift must not score ~0"

    # Dimension mismatch is an error, never a silent 0 or a resize.
    try:
        score(base, base[:20])
        raise AssertionError("dimension mismatch must raise")
    except ValueError:
        pass

    # tau: the floor binds when calibration comes back perfectly clean, and the
    # abandon rule fires rather than returning a huge usable-looking threshold.
    assert tau_from_noise(0.0) == TAU_FLOOR, "tau floor must bind at zero noise"
    assert tau_from_noise(1e-4) == 4e-4
    try:
        tau_from_noise(TAU_ABANDON * 1.1)
        raise AssertionError("noise above the abandon limit must not yield a tau")
    except SystemExit:
        pass

    # Verdict table: every cell reachable, boundaries on the documented side.
    t = 1e-5
    assert verdict(0.10, t, t) == "FIXED"
    assert verdict(0.10, 0.04, t) == "PARTIAL"
    assert verdict(0.10, 0.05, t) == "PARTIAL", "s1 == 0.5*s0 is PARTIAL"
    assert verdict(0.10, 0.08, t) == "UNCHANGED"
    assert verdict(0.10, 0.10, t) == "UNCHANGED", "s1 == s0 is UNCHANGED, not WORSE"
    assert verdict(0.10, 0.11, t) == "WORSE"
    assert verdict(0.0, 0.0, t, control=True) == "PRESERVED"
    assert verdict(0.0, 0.5, t, control=True) == "DAMAGED"
    # ...and the reachability arithmetic ORACLE.md requires of every seeded fault.
    assert verdict(1.5 * t, 0.7 * t, t) == "FIXED"
    assert "PARTIAL" not in {verdict(1.5 * t, x * t, t) for x in np.linspace(0, 1.5, 200)}, \
        "with s0 < 2*tau the PARTIAL cell must be unreachable -- that is why the rule exists"

    # The threshold actually delivered to callers must equal the pre-registered
    # rule applied to the recorded noise. Nothing checked this before: review
    # finding 2 inflated load_tau's return 50x and every guard stayed green,
    # because cmd_check never called it. Verified independently of load_tau's
    # own internal consistency check, so a mutated `return` is still caught.
    if (HERE / "calibration.json").exists():
        cal = read_calibration()
        delivered = load_tau()
        expected = tau_from_noise(cal["n_max"])
        assert delivered == expected, (
            f"load_tau() delivers {delivered!r} but the pre-registered rule on the "
            f"recorded n_max={cal['n_max']!r} gives {expected!r}")
        assert delivered == TAU_FLOOR, (
            f"tau is {delivered!r}; this study's calibration pins it at the floor "
            f"{TAU_FLOOR!r} and a change here invalidates every published verdict")

    # score() == 0 does NOT mean the images are identical -- it means no pixel
    # differs by more than CHANNEL_TOL. Review finding 3 caught the README
    # claiming otherwise, so the distinction is now asserted rather than assumed.
    near = base.copy()
    near[3, 3, 0] += CHANNEL_TOL
    assert score(base, near) == 0.0
    assert raw_differing(base, near) == (1, CHANNEL_TOL), \
        "raw_differing must see a change that score() tolerates, or the two agree wrongly"

    print("  vis.py self-check: all assertions passed")


if __name__ == "__main__":
    cmd = sys.argv[1] if len(sys.argv) > 1 else "check"
    if cmd == "check":
        cmd_check()
    elif cmd == "shoot":
        cmd_shoot(sys.argv[2] if len(sys.argv) > 2 else None)
    elif cmd == "calibrate":
        cmd_calibrate()
    elif cmd == "seed":
        cmd_seed()
    elif cmd == "score":
        print(f"{score(sys.argv[2], sys.argv[3]):.6e}")
    else:
        raise SystemExit(__doc__)
