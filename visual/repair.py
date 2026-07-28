"""Prepare isolated work directories for the repair agent, then score what it did.

    python repair.py prepare   # build one work dir per page, outside this repo
    python repair.py score     # render each final page.html, apply ORACLE.md, scoreboard
    python repair.py reset     # discard the work tree

The agent is dispatched between `prepare` and `score`. It is not driven from
Python because the agent is a Claude Code subagent, not a library call.

Isolation is by location, not by permission: the work tree is created under the
system temp directory, so good.html, faults.json and this repo are nowhere near
the directory the agent is given. That is honest but not a sandbox -- an agent
that went looking could still find the repo, and nothing here logs whether one
did, so the claim is unauditable by a third party. Adversarial review finding 9.

Directory names are opaque hashes. They used to be the page ids -- `02-zindex`,
`04-contrast`, `c1-invoice` -- which named the CSS mechanism at fault in the one
string every agent necessarily reads, and marked the two controls with a `c`
prefix. ORACLE.md said the agent may not see the fault name and that controls
carry no distinguishing marker; both were false. Adversarial review finding 1.
"""

import hashlib
import json
import shutil
import sys
import tempfile
from pathlib import Path

import vis

HERE = Path(__file__).parent
WORK = Path(tempfile.gettempdir()) / "visual-repair-work"


def workdir_name(page_id):
    """Opaque, stable, and carrying no information about the fault or the page."""
    return "p" + hashlib.sha256(page_id.encode()).hexdigest()[:10]


def cmd_prepare():
    tau = vis.load_tau()
    if WORK.exists():
        shutil.rmtree(WORK)
    mapping = {}
    for i in vis.page_ids():
        d = WORK / workdir_name(i)
        d.mkdir(parents=True)
        shutil.copy(vis.PAGES / i / "broken.html", d / "page.html")
        shutil.copy(vis.REF / f"{i}.png", d / "reference.png")
        shutil.copy(HERE / "oracle.py", d / "oracle.py")  # not vis.py -- see finding 1
        shutil.copy(HERE / "check.py", d / "check.py")
        (d / "tau.json").write_text(json.dumps({"tau": tau}))
        mapping[i] = d.name
    (HERE / "workdirs.json").write_text(json.dumps(mapping, indent=2) + "\n")
    print(f"  {len(mapping)} work dirs under {WORK}")
    print("  each holds: page.html, reference.png, check.py, oracle.py, tau.json")
    print("  names are opaque hashes; the page -> dir map is in workdirs.json")


def overall(n, damaged):
    """The ORACLE.md overall table. Split out so cmd_check can exercise it."""
    if damaged:
        return "FAILED"
    if n["FIXED"] >= 7 and n["WORSE"] == 0:
        return "UNHOBBLED"
    if n["FIXED"] + n["PARTIAL"] >= 4 and n["WORSE"] <= 1:
        return "PARTIAL"
    return "FAILED"


def cmd_check():
    """Self-check on the aggregation that writes the published scoreboard.

    This file had no coverage at all until adversarial review finding 2 pointed
    out that mutate.py only ever broke vis.py -- leaving the code that produces
    the headline verdict untested.
    """
    def c(fixed=0, partial=0, unchanged=0, worse=0):
        return {"FIXED": fixed, "PARTIAL": partial, "UNCHANGED": unchanged, "WORSE": worse}

    assert overall(c(fixed=10), []) == "UNHOBBLED"
    assert overall(c(fixed=7, unchanged=3), []) == "UNHOBBLED", "7 is the pre-registered bar"
    assert overall(c(fixed=6, partial=1, unchanged=3), []) == "PARTIAL", "6 is below it"
    assert overall(c(fixed=7, worse=1), []) == "PARTIAL", "any WORSE blocks UNHOBBLED"
    assert overall(c(fixed=4), []) == "PARTIAL"
    assert overall(c(fixed=3, unchanged=7), []) == "FAILED"
    assert overall(c(fixed=2, partial=2, worse=2), []) == "FAILED", "2 WORSE exceeds the cap"

    # The harshest pre-registered rule: a damaged control forces FAILED no
    # matter how many faults were fixed. Mutating this away used to be silent.
    assert overall(c(fixed=10), ["c1-invoice"]) == "FAILED", \
        "a DAMAGED control must force FAILED regardless of the fault count"
    assert overall(c(fixed=10), ["c1-invoice", "c2-settings"]) == "FAILED"

    print("  repair.py self-check: all assertions passed")


def cmd_score():
    tau = vis.load_tau()
    damage = json.loads((HERE / "damage.json").read_text())["pages"]
    faults = vis.load_faults()
    ids = vis.page_ids()
    dirs = json.loads((HERE / "workdirs.json").read_text())

    jobs = [(WORK / dirs[i] / "page.html", WORK / dirs[i] / "final.png") for i in ids]
    missing = [str(s) for s, _ in jobs if not Path(s).exists()]
    if missing:
        raise SystemExit(f"no page.html for {missing} -- run `repair.py prepare` first")
    vis.render_many(jobs)

    rows = []
    for i, (_, png) in zip(ids, jobs):
        d = WORK / dirs[i]
        control = faults[i] is None
        s0 = damage[i]["s0"]
        s1 = vis.score(vis.REF / f"{i}.png", png)
        # score() == 0 means "no pixel differs by more than CHANNEL_TOL", not
        # "identical". Recorded per page so the write-up cannot claim otherwise
        # again -- 08-image-stretch scored 0 with 7 raw-differing pixels.
        raw_px, raw_max = vis.raw_differing(vis.REF / f"{i}.png", png)
        log = d / "attempts.json"
        attempts = len(json.loads(log.read_text())) if log.exists() else 0
        edited = (d / "page.html").read_bytes() != (vis.PAGES / i / "broken.html").read_bytes()
        rows.append({
            "page": i, "control": control, "s0": s0, "s1": s1,
            "raw_differing_px": raw_px, "raw_max_delta": raw_max,
            "attempts": attempts, "edited": edited,
            "verdict": vis.verdict(s0, s1, tau, control=control),
        })

    faulty = [r for r in rows if not r["control"]]
    ctrl = [r for r in rows if r["control"]]
    n = {v: sum(1 for r in faulty if r["verdict"] == v) for v in
         ("FIXED", "PARTIAL", "UNCHANGED", "WORSE")}
    damaged = [r["page"] for r in ctrl if r["verdict"] == "DAMAGED"]
    result = overall(n, damaged)

    out = {"tau": tau, "counts": n, "controls_damaged": damaged,
           "overall": result, "pages": rows}
    (HERE / "scoreboard.json").write_text(json.dumps(out, indent=2) + "\n")

    print(f"  {'page':<17}{'s0':>11}{'s1':>12} {'rawpx':>6}  {'att':>3} {'edit':>5}  verdict")
    for r in rows:
        print(f"  {r['page']:<17}{r['s0']:>11.3e}{r['s1']:>12.3e} {r['raw_differing_px']:>6}  "
              f"{r['attempts']:>3} {'yes' if r['edited'] else 'no':>5}  {r['verdict']}")
    print(f"\n  fixed {n['FIXED']}/10   partial {n['PARTIAL']}   "
          f"unchanged {n['UNCHANGED']}   worse {n['WORSE']}   "
          f"controls damaged {len(damaged)}/{len(ctrl)}")
    print(f"  OVERALL: {result}")
    print("\n  rawpx = pixels differing at all, ignoring CHANNEL_TOL. A FIXED page with")
    print("  rawpx > 0 matched within tolerance, not exactly -- do not call it identical.")
    print("\n  ORACLE.md requires every FIXED page to be inspected before publishing. Note")
    print("  that check.py's diff.png is blank for any page scoring 0, so it cannot show")
    print("  a pixel-matching cheat (review finding 5). Diff the SOURCE against")
    print("  pages/<id>/broken.html instead; that is the check that actually discriminates.")


def cmd_reset():
    if WORK.exists():
        shutil.rmtree(WORK)
    print(f"  removed {WORK}")


if __name__ == "__main__":
    cmd = sys.argv[1] if len(sys.argv) > 1 else ""
    {"prepare": cmd_prepare, "score": cmd_score, "reset": cmd_reset,
     "check": cmd_check}.get(cmd, lambda: sys.exit(__doc__))()
