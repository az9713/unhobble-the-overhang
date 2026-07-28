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

# (name, [(find, replace), ...], argv for the guard that must catch it, why it matters)
MUTATIONS = [
    ("boundary: count a difference of exactly CHANNEL_TOL",
     [("d = np.abs(A - B).max(axis=2)\n    return float((d > CHANNEL_TOL)",
       "d = np.abs(A - B).max(axis=2)\n    return float((d >= CHANNEL_TOL)")],
     ["check"],
     "off-by-one on the pre-registered tolerance; every score shifts"),

    ("scorer is blind: always return 0.0",
     [("    d = np.abs(A - B).max(axis=2)\n    return float((d > CHANNEL_TOL).sum())"
       " / (A.shape[0] * A.shape[1])",
       "    return 0.0")],
     ["check"],
     "every page scores FIXED, including the ones nobody touched"),

    ("dimension mismatch silently cropped instead of raised",
     [('    if A.shape != B.shape:\n        raise ValueError(f"dimension mismatch: '
       '{A.shape} vs {B.shape}")',
       "    if A.shape != B.shape:\n        h = min(A.shape[0], B.shape[0])"
       "\n        A, B = A[:h], B[:h]")],
     ["check"],
     "a page that changed height gets graded on the part that happens to line up"),

    ("tau loses its floor",
     [("    return max(TAU_MARGIN * n_max, TAU_FLOOR)", "    return TAU_MARGIN * n_max")],
     ["check"],
     "perfectly clean calibration collapses tau to 0 and demands exact pixel equality"),

    ("tau loses its abandon rule",
     [("    if n_max > TAU_ABANDON:", "    if False:")],
     ["check"],
     "a noisy renderer yields a huge usable-looking threshold that swallows real faults"),

    ("verdict calls any improvement FIXED",
     [("    if s1 <= tau:\n        return \"FIXED\"", "    if s1 < s0:\n        return \"FIXED\""),
      ("    if s1 > s0:\n        return \"WORSE\"", "    if s1 > s0 * 1.0000001:\n        return \"WORSE\"")],
     ["check"],
     "the headline count becomes 'the agent changed something', not 'the agent fixed it'"),

    ("positive control compares the reference against itself",
     [('        sighted[i] = score(REF / f"{i}.png", out_png)',
       '        sighted[i] = score(REF / f"{i}.png", REF / f"{i}.png")'),
      ("CALIB_REPEATS = 5", "CALIB_REPEATS = 1"),
      ("CALIB_PROCESSES = 2", "CALIB_PROCESSES = 1")],
     ["calibrate"],
     "the check added in ORACLE.md addendum 1 stops being able to detect blindness"),
]

# Used only by `selftest`: weakening this assertion must make mutation 0 survive.
WEAKEN = ('    at[1, 1, 0] += CHANNEL_TOL\n    assert score(base, at) == 0.0, '
          '"a difference of exactly CHANNEL_TOL must not count"',
          "    pass  # guard removed by mutate.py selftest")


def run(argv):
    return subprocess.run([sys.executable, "vis.py", *argv], cwd=HERE,
                          capture_output=True, text=True)


def apply(original, edits):
    src = original
    for find, replace in edits:
        if src.count(find) != 1:
            raise SystemExit(f"mutation target not found exactly once:\n{find!r}")
        src = src.replace(find, replace)
    VIS.write_text(src, newline="")
    return src


def sweep(original, extra_edits=()):
    """Returns list of (name, caught: bool)."""
    results = []
    for name, edits, argv, why in MUTATIONS:
        try:
            apply(original, list(extra_edits) + edits)
            caught = run(argv).returncode != 0
        finally:
            VIS.write_text(original, newline="")
        results.append((name, caught, why))
        print(f"  {'CAUGHT' if caught else 'GREEN '}  {name}")
        if not caught:
            print(f"           ^ guard is decorative -- {why}")
    return results


def main(selftest=False):
    original = VIS.read_text()
    try:
        # Refuse to run against a vis.py that is already broken. A green sweep
        # would then be seven phantom catches, which is exactly the moment a
        # clean result is most misleading and least earned.
        base = run(["check"])
        if base.returncode != 0:
            print(base.stdout + base.stderr)
            raise SystemExit(
                "REFUSING: vis.py check does not pass unmutated, so a caught "
                "mutation cannot be distinguished from a file that was already broken."
            )

        if selftest:
            print("  selftest: removing the CHANNEL_TOL boundary assertion, then "
                  "re-running the mutation it exists to catch")
            name, edits, argv, _ = MUTATIONS[0]
            try:
                apply(original, [WEAKEN] + edits)
                caught = run(argv).returncode != 0
            finally:
                VIS.write_text(original, newline="")
            if caught:
                raise SystemExit(
                    "  FAILED: the mutation was still caught after its guard was removed, "
                    "so something other than that assertion is catching it and this file "
                    "cannot tell which guard is doing the work.")
            print("  GREEN, as required -- mutate.py can report a surviving mutation.")
            print("  selftest passed: a decorative guard is detectable, not just assumed.")
            return 0

        print(f"  {len(MUTATIONS)} mutations against vis.py\n")
        results = sweep(original)
        survivors = [n for n, caught, _ in results if not caught]
        print()
        if survivors:
            print(f"  {len(survivors)} mutation(s) survived: {survivors}")
            return 1
        print(f"  all {len(results)} mutations caught")
        return 0
    finally:
        if VIS.read_text() != original:
            VIS.write_text(original, newline="")


if __name__ == "__main__":
    sys.exit(main(selftest=len(sys.argv) > 1 and sys.argv[1] == "selftest"))
