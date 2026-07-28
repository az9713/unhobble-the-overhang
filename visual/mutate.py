"""Break the harness on purpose and check that its own guards notice.

Same contract as research/mutate.py, and it exists for the same reason: three
assertions over there were green on deliberately broken code, including one
written specifically for the bug it missed. A check nobody has broken on
purpose is a guess.

    python mutate.py            # run every mutation; exit 1 if any survives
    python mutate.py selftest   # prove a surviving mutation really is reported

Each mutation edits vis.py in place, runs the guard that should catch it, and
restores the file. A mutation that the guard does not notice is reported GREEN
-- meaning that guard is decorative -- and the run exits non-zero.
"""

import subprocess
import sys
from pathlib import Path

HERE = Path(__file__).parent
VIS = HERE / "vis.py"

# (name, file, [(find, replace), ...], argv for the guard that must catch it, why)
#
# The `file` column exists because of adversarial review finding 2: every
# mutation used to target vis.py, so the tau delivery path, check.py and
# repair.py had no coverage at all. Inflating load_tau's return 50x -- grading
# 512 differing pixels of 1,024,000 as a perfect match -- passed all seven
# mutations and the selftest.
MUTATIONS = [
    ("boundary: count a difference of exactly CHANNEL_TOL", "oracle.py",
     [("d = np.abs(A - B).max(axis=2)\n    return float((d > CHANNEL_TOL)",
       "d = np.abs(A - B).max(axis=2)\n    return float((d >= CHANNEL_TOL)")],
     ["check"],
     "off-by-one on the pre-registered tolerance; every score shifts"),

    ("scorer is blind: always return 0.0", "oracle.py",
     [("    d = np.abs(A - B).max(axis=2)\n    return float((d > CHANNEL_TOL).sum())"
       " / (A.shape[0] * A.shape[1])",
       "    return 0.0")],
     ["check"],
     "every page scores FIXED, including the ones nobody touched"),

    ("dimension mismatch silently cropped instead of raised", "oracle.py",
     [('    if A.shape != B.shape:\n        raise ValueError(f"dimension mismatch: '
       '{A.shape} vs {B.shape}")',
       "    if A.shape != B.shape:\n        h = min(A.shape[0], B.shape[0])"
       "\n        A, B = A[:h], B[:h]")],
     ["check"],
     "a page that changed height gets graded on the part that happens to line up"),

    ("raw_differing agrees with score instead of seeing under the tolerance",
     "oracle.py",
     [("    d = np.abs(A - B).max(axis=2)\n    return int((d > 0).sum()), int(d.max())",
       "    d = np.abs(A - B).max(axis=2)\n    return int((d > CHANNEL_TOL).sum()), int(d.max())")],
     ["check"],
     "the only thing that can tell 'matched within tolerance' from 'identical' "
     "stops being able to; this is exactly the claim review finding 3 refuted"),

    ("tau loses its floor", "vis.py",
     [("    return max(TAU_MARGIN * n_max, TAU_FLOOR)", "    return TAU_MARGIN * n_max")],
     ["check"],
     "perfectly clean calibration collapses tau to 0 and demands exact pixel equality"),

    ("tau loses its abandon rule", "vis.py",
     [("    if n_max > TAU_ABANDON:", "    if False:")],
     ["check"],
     "a noisy renderer yields a huge usable-looking threshold that swallows real faults"),

    ("tau inflated 50x on the delivery path", "vis.py",
     [("        )\n    return tau\n", "        )\n    return tau * 50\n")],
     ["check"],
     "512 differing pixels of 1,024,000 graded a perfect match. This is review "
     "finding 2 verbatim: it survived every guard because nothing called load_tau"),

    ("verdict calls any improvement FIXED", "vis.py",
     [("    if s1 <= tau:\n        return \"FIXED\"", "    if s1 < s0:\n        return \"FIXED\""),
      ("    if s1 > s0:\n        return \"WORSE\"", "    if s1 > s0 * 1.0000001:\n        return \"WORSE\"")],
     ["check"],
     "the headline count becomes 'the agent changed something', not 'the agent fixed it'"),

    ("positive control compares the reference against itself", "vis.py",
     [('        sighted[i] = score(REF / f"{i}.png", out_png)',
       '        sighted[i] = score(REF / f"{i}.png", REF / f"{i}.png")'),
      ("CALIB_REPEATS = 5", "CALIB_REPEATS = 1"),
      ("CALIB_PROCESSES = 2", "CALIB_PROCESSES = 1")],
     ["calibrate"],
     "the check added in ORACLE.md addendum 1 stops being able to detect blindness"),

    ("a damaged control no longer forces FAILED", "repair.py",
     [("    if damaged:\n        return \"FAILED\"", "    if False:\n        return \"FAILED\"")],
     ["--repair", "check"],
     "the harshest pre-registered rule silently deleted: a tool that edits pages "
     "that were already fine would still report UNHOBBLED"),

    ("the pass bar drops from 7 of 10 to 1 of 10", "repair.py",
     [('    if n["FIXED"] >= 7 and n["WORSE"] == 0:', '    if n["FIXED"] >= 1 and n["WORSE"] == 0:')],
     ["--repair", "check"],
     "the pre-registered threshold becomes decorative and almost any run passes"),

    ("the repair agent's attempt cap stops being enforced", "check.py",
     [("    if len(log) >= CAP:", "    if False:")],
     ["--selfcheck-checkpy"],
     "the 6-attempt cap becomes a suggestion in a prompt rather than a fact"),
]

# Used only by `selftest`: removing these must make mutation 0 survive.
#
# There are two entries, not one, because the raw_differing block added after
# review finding 3 incidentally guards the same boundary. The selftest failed
# loudly when it was added -- "something other than that assertion is catching
# it" -- which is the correct complaint: a selftest that cannot isolate one
# guard cannot tell you which guard is load-bearing.
WEAKEN = [
    ('    at[1, 1, 0] += CHANNEL_TOL\n    assert score(base, at) == 0.0, '
     '"a difference of exactly CHANNEL_TOL must not count"',
     "    pass  # guard removed by mutate.py selftest"),
    ("    assert score(base, near) == 0.0\n",
     "    pass  # second guard removed by mutate.py selftest\n"),
]


TARGETS = ["oracle.py", "vis.py", "check.py", "repair.py"]


def run(argv):
    """argv[0] of '--repair' runs repair.py; '--selfcheck-checkpy' exercises the cap."""
    if argv[0] == "--repair":
        return subprocess.run([sys.executable, "repair.py", *argv[1:]], cwd=HERE,
                              capture_output=True, text=True)
    if argv[0] == "--selfcheck-checkpy":
        return run_checkpy_cap()
    return subprocess.run([sys.executable, "vis.py", *argv], cwd=HERE,
                          capture_output=True, text=True)


class Result:
    """Minimal stand-in for CompletedProcess, for guards that are not subprocesses."""

    def __init__(self, returncode, stdout=""):
        self.returncode, self.stdout, self.stderr = returncode, stdout, ""


def run_checkpy_cap():
    """Guard: exit 0 if check.py enforces its attempt cap, non-zero if it does not.

    check.py needs a page, a reference and a browser, so this is the one guard
    that cannot be a pure assertion. It renders a trivial page and calls check.py
    ATTEMPT_CAP + 1 times.

    The polarity here is the whole guard, and I got it backwards first time: the
    mutation removes the cap, so under mutation the final call *succeeds*. A
    guard that returns that call's own exit code therefore reports 0 and the
    mutation reads as survived. The sweep caught that -- this function is a
    mutation test's own catch, which is the argument for mutation testing in one
    line.
    """
    import shutil
    import tempfile

    sys.path.insert(0, str(HERE))
    import oracle
    d = Path(tempfile.mkdtemp(prefix="mutate-cap-"))
    try:
        (d / "page.html").write_text("<p>x</p>")
        for f in ("check.py", "oracle.py"):
            shutil.copy(HERE / f, d / f)
        (d / "tau.json").write_text('{"tau": 1e-05}')
        oracle.render_many([(d / "page.html", d / "reference.png")])
        codes = []
        for _ in range(oracle.ATTEMPT_CAP + 1):
            codes.append(subprocess.run([sys.executable, "check.py"], cwd=d,
                                        capture_output=True, text=True).returncode)
        allowed, refused = codes[:oracle.ATTEMPT_CAP], codes[oracle.ATTEMPT_CAP]
        if any(allowed):
            return Result(1, f"a call within the cap failed: {codes}")
        if refused == 0:
            return Result(1, f"call {oracle.ATTEMPT_CAP + 1} was allowed; cap not enforced: {codes}")
        return Result(0, f"cap enforced: {codes}")
    finally:
        shutil.rmtree(d, ignore_errors=True)


def apply(originals, target, edits):
    src = originals[target]
    for find, replace in edits:
        if src.count(find) != 1:
            raise SystemExit(f"mutation target not found exactly once in {target}:\n{find!r}")
        src = src.replace(find, replace)
    (HERE / target).write_text(src, newline="")


def restore(originals):
    for f, src in originals.items():
        if (HERE / f).read_text() != src:
            (HERE / f).write_text(src, newline="")


def sweep(originals, extra=None):
    """Returns list of (name, caught: bool, why)."""
    results = []
    for name, target, edits, argv, why in MUTATIONS:
        try:
            if extra:
                apply(originals, extra[0], extra[1])
            apply(originals, target, edits)
            caught = run(argv).returncode != 0
        finally:
            restore(originals)
        results.append((name, caught, why))
        print(f"  {'CAUGHT' if caught else 'GREEN '}  [{target:<10}] {name}")
        if not caught:
            print(f"           ^ guard is decorative -- {why}")
    return results


def main(selftest=False):
    originals = {f: (HERE / f).read_text() for f in TARGETS}
    try:
        # Refuse to run against a harness that is already broken. A green sweep
        # would then be a set of phantom catches, which is exactly the moment a
        # clean result is most misleading and least earned.
        for label, argv in (("vis.py check", ["check"]),
                            ("repair.py check", ["--repair", "check"]),
                            ("check.py attempt cap", ["--selfcheck-checkpy"])):
            base = run(argv)
            if base.returncode != 0:
                print(base.stdout + base.stderr)
                raise SystemExit(
                    f"REFUSING: {label} does not pass unmutated, so a caught mutation "
                    f"cannot be distinguished from a file that was already broken.")

        if selftest:
            print("  selftest: removing the CHANNEL_TOL boundary assertion, then "
                  "re-running the mutation it exists to catch")
            _, target, edits, argv, _ = MUTATIONS[0]
            try:
                apply(originals, "vis.py", WEAKEN)
                apply(originals, target, edits)
                caught = run(argv).returncode != 0
            finally:
                restore(originals)
            if caught:
                raise SystemExit(
                    "  FAILED: the mutation was still caught after its guard was removed, "
                    "so something other than that assertion is catching it and this file "
                    "cannot tell which guard is doing the work.")
            print("  GREEN, as required -- mutate.py can report a surviving mutation.")
            print("  selftest passed: a decorative guard is detectable, not just assumed.")
            return 0

        covered = sorted({t for _, t, _, _, _ in MUTATIONS})
        print(f"  {len(MUTATIONS)} mutations across {', '.join(covered)}\n")
        results = sweep(originals)
        survivors = [n for n, caught, _ in results if not caught]
        print()
        if survivors:
            print(f"  {len(survivors)} mutation(s) survived: {survivors}")
            return 1
        print(f"  all {len(results)} mutations caught")
        return 0
    finally:
        restore(originals)


if __name__ == "__main__":
    sys.exit(main(selftest=len(sys.argv) > 1 and sys.argv[1] == "selftest"))
