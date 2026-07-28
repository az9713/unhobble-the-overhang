"""Mutation-test the self-check: break the code deliberately, see if `run.py check` notices.

    python mutate.py

A guard nobody has broken on purpose is a guess. Every mutation below reinstates a bug that was
actually made during this investigation, and every one of them passed the suite when first tried
— including the assertion written specifically to catch the first. Run this after touching
run.py; a mutation reported GREEN means the guard for it is decorative.
"""
import shutil
import subprocess
import sys
from pathlib import Path

HERE = Path(__file__).parent
TMP = HERE / ".mutate_tmp"

MUTATIONS = {
    "load() ordering — reinstates the 1993-02-01 off-by-one": (
        '    df = fetch("SPY")\n    df["ret"] = df[basis].pct_change()\n'
        '    return trim_partial_months(df).dropna(subset=["ret"]).reset_index(drop=True)',
        '    df = fetch("SPY")\n    df = trim_partial_months(df)\n'
        '    df["ret"] = df[basis].pct_change()\n'
        '    return df.dropna(subset=["ret"]).reset_index(drop=True)'),
    "Wilcoxon answers the opposite hypothesis": (
        'stats.wilcoxon(mon, alternative="greater")',
        'stats.wilcoxon(mon, alternative="less")'),
    "load() ignores `basis` — zeroes the 0.87bps dividend finding": (
        '    df["ret"] = df[basis].pct_change()',
        '    df["ret"] = df["adjclose"].pct_change()'),
}


def run(path):
    return subprocess.run([sys.executable, str(path), "check"], capture_output=True, text=True)


def main():
    TMP.mkdir(exist_ok=True)
    shutil.copy(HERE / "spy.csv", TMP / "spy.csv")
    orig = (HERE / "run.py").read_text()

    (TMP / "run.py").write_text(orig)
    base = run(TMP / "run.py")
    print(f"baseline (unmutated): {'PASS' if base.returncode == 0 else 'FAIL — fix this first'}")
    if base.returncode != 0:
        print(base.stderr[-500:])
        return 1

    failures = 0
    for name, (before, after) in MUTATIONS.items():
        if before not in orig:
            print(f"  SKIP   {name}\n         pattern not found — mutation is stale, update it")
            failures += 1
            continue
        (TMP / "run.py").write_text(orig.replace(before, after, 1))
        r = run(TMP / "run.py")
        if r.returncode:
            last = [x for x in r.stderr.strip().splitlines() if x.strip()][-1:]
            print(f"  CAUGHT {name}\n         {last[0][:100] if last else ''}")
        else:
            print(f"  GREEN  {name}\n         >>> the suite passes on broken code — guard is decorative")
            failures += 1

    shutil.rmtree(TMP, ignore_errors=True)
    print("\nall mutations caught" if not failures else f"\n{failures} unguarded")
    return 1 if failures else 0


if __name__ == "__main__":
    sys.exit(main())
