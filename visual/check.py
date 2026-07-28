"""Render page.html and score it against reference.png. Copied into each work dir.

This is the only feedback the repair agent gets. It imports oracle.py -- copied
in alongside it -- so the number the agent optimises is produced by exactly the
same code that scores the final result. A separate reimplementation here could
drift, and the agent would be steering by a different oracle than the one that
grades it.

It used to import the whole of vis.py, which was copied in. That leaked the
experiment's design to its own subject: vis.py contains cmd_seed, including the
line `out = src  # control: byte-identical, and the agent cannot tell`, a
faults.json reader, and the paths to good.html. Adversarial review finding 1.

    python check.py
"""

import json
import sys
from pathlib import Path

import numpy as np
from PIL import Image

import oracle as vis

HERE = Path(__file__).parent
CAP = vis.ATTEMPT_CAP
TAU = json.loads((HERE / "tau.json").read_text())["tau"]
LOG = HERE / "attempts.json"


def main():
    log = json.loads(LOG.read_text()) if LOG.exists() else []
    if len(log) >= CAP:
        sys.exit(
            f"Attempt cap of {CAP} reached. No further checks are available. "
            f"Leave page.html in whatever state you want scored."
        )

    vis.render_many([(HERE / "page.html", HERE / "attempt.png")])
    s = vis.score(HERE / "reference.png", HERE / "attempt.png")
    log.append(s)
    LOG.write_text(json.dumps(log))

    # Diff mask, derived only from the reference and the agent's own render --
    # both of which it is allowed to see. Changed pixels in magenta.
    ref = vis.load_rgb(HERE / "reference.png")
    got = vis.load_rgb(HERE / "attempt.png")
    mask = np.abs(ref - got).max(axis=2) > vis.CHANNEL_TOL
    out = (got // 3 + 170).astype(np.uint8)          # washed out background
    out[mask] = [255, 0, 255]
    Image.fromarray(out).save(HERE / "diff.png")

    print(f"attempt {len(log)}/{CAP}   score = {s:.6e}")
    if s <= TAU:
        print(f"MATCH -- at or below the pass threshold of {TAU:.1e}. You are done.")
    else:
        print(f"still differs -- pass threshold is {TAU:.1e}")
        print(f"changed pixels: {int(mask.sum()):,} of {mask.size:,}")
        rows = np.where(mask.any(axis=1))[0]
        cols = np.where(mask.any(axis=0))[0]
        print(f"bounding box of the difference: x {cols[0]}-{cols[-1]}, y {rows[0]}-{rows[-1]}")
        print("look at diff.png (magenta = changed), attempt.png and reference.png")
    if log:
        print(f"history: {' -> '.join(f'{x:.3e}' for x in log)}")


if __name__ == "__main__":
    main()
