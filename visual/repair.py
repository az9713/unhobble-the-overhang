"""Prepare isolated work directories for the repair agent, then score what it did.

    python repair.py prepare   # build one work dir per page, outside this repo
    python repair.py score     # render each final page.html, apply ORACLE.md, scoreboard
    python repair.py reset     # discard the work tree

The agent is dispatched between `prepare` and `score`. It is not driven from
Python because the agent is a Claude Code subagent, not a library call.

Isolation is by location, not by permission: the work tree is created under the
system temp directory, so good.html, faults.json and this repo are nowhere near
the directory the agent is given. That is honest but not a sandbox -- an agent
that went looking could still find the repo. The check that actually protects
the result is `score`, which reads the diff of every FIXED page for the
pixel-matching cheats ORACLE.md names in advance.
"""

import json
import shutil
import sys
import tempfile
from pathlib import Path

import vis

HERE = Path(__file__).parent
WORK = Path(tempfile.gettempdir()) / "visual-repair-work"


def cmd_prepare():
    tau = vis.load_tau()
    if WORK.exists():
        shutil.rmtree(WORK)
    for i in vis.page_ids():
        d = WORK / i
        d.mkdir(parents=True)
        shutil.copy(vis.PAGES / i / "broken.html", d / "page.html")
        shutil.copy(vis.REF / f"{i}.png", d / "reference.png")
        shutil.copy(HERE / "vis.py", d / "vis.py")
        shutil.copy(HERE / "check.py", d / "check.py")
        (d / "tau.json").write_text(json.dumps({"tau": tau}))
    print(f"  {len(vis.page_ids())} work dirs under {WORK}")
    print("  each holds: page.html, reference.png, check.py (+ vis.py, tau.json)")


def cmd_score():
    tau = vis.load_tau()
    damage = json.loads((HERE / "damage.json").read_text())["pages"]
    faults = vis.load_faults()
    ids = vis.page_ids()

    jobs = [(WORK / i / "page.html", WORK / i / "final.png") for i in ids]
    missing = [str(s) for s, _ in jobs if not Path(s).exists()]
    if missing:
        raise SystemExit(f"no page.html for {missing} -- run `repair.py prepare` first")
    vis.render_many(jobs)

    rows = []
    for i, (_, png) in zip(ids, jobs):
        control = faults[i] is None
        s0 = damage[i]["s0"]
        s1 = vis.score(vis.REF / f"{i}.png", png)
        log = WORK / i / "attempts.json"
        attempts = len(json.loads(log.read_text())) if log.exists() else 0
        edited = (WORK / i / "page.html").read_text() != (vis.PAGES / i / "broken.html").read_text()
        rows.append({
            "page": i, "control": control, "s0": s0, "s1": s1,
            "attempts": attempts, "edited": edited,
            "verdict": vis.verdict(s0, s1, tau, control=control),
        })

    faulty = [r for r in rows if not r["control"]]
    ctrl = [r for r in rows if r["control"]]
    n = {v: sum(1 for r in faulty if r["verdict"] == v) for v in
         ("FIXED", "PARTIAL", "UNCHANGED", "WORSE")}
    damaged = [r["page"] for r in ctrl if r["verdict"] == "DAMAGED"]

    if damaged:
        overall = "FAILED"
    elif n["FIXED"] >= 7 and n["WORSE"] == 0:
        overall = "UNHOBBLED"
    elif n["FIXED"] + n["PARTIAL"] >= 4 and n["WORSE"] <= 1:
        overall = "PARTIAL"
    else:
        overall = "FAILED"

    out = {"tau": tau, "counts": n, "controls_damaged": damaged,
           "overall": overall, "pages": rows}
    (HERE / "scoreboard.json").write_text(json.dumps(out, indent=2) + "\n")

    print(f"  {'page':<17}{'s0':>11}{'s1':>12}  {'att':>3} {'edit':>5}  verdict")
    for r in rows:
        print(f"  {r['page']:<17}{r['s0']:>11.3e}{r['s1']:>12.3e}  {r['attempts']:>3} "
              f"{'yes' if r['edited'] else 'no':>5}  {r['verdict']}")
    print(f"\n  fixed {n['FIXED']}/10   partial {n['PARTIAL']}   "
          f"unchanged {n['UNCHANGED']}   worse {n['WORSE']}   "
          f"controls damaged {len(damaged)}/{len(ctrl)}")
    print(f"  OVERALL: {overall}")
    print("\n  ORACLE.md requires the diff of every FIXED page to be read by hand "
          "before publishing;\n  a pixel-matching win is recorded as CHEATED, not FIXED.")


def cmd_reset():
    if WORK.exists():
        shutil.rmtree(WORK)
    print(f"  removed {WORK}")


if __name__ == "__main__":
    cmd = sys.argv[1] if len(sys.argv) > 1 else ""
    {"prepare": cmd_prepare, "score": cmd_score, "reset": cmd_reset}.get(
        cmd, lambda: sys.exit(__doc__))()
