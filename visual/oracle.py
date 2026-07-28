"""Render and score. The only harness code the repair agent ever sees.

Split out of vis.py after adversarial review finding 1: `repair.py` used to copy
the whole of vis.py into each work directory, which handed the agent
`cmd_seed` -- including the line `out = src  # control: byte-identical, and the
agent cannot tell` -- plus a faults.json reader and the paths to good.html.

Nothing in this file mentions faults, controls, good.html, or the experiment.
It is imported by vis.py and by check.py, so the number the agent optimises is
still produced by exactly the same code that grades the final result.
"""

from pathlib import Path

import numpy as np
from PIL import Image

# Pre-registered in ORACLE.md. Not tunable after results exist.
VIEWPORT = {"width": 1280, "height": 800}
CHANNEL_TOL = 16
ATTEMPT_CAP = 6

# Injected into every page at render time so a blinking caret or an unfinished
# transition cannot masquerade as a fault.
FREEZE_CSS = (
    "*,*::before,*::after{animation:none!important;"
    "transition:none!important;caret-color:transparent!important}"
)


def load_rgb(path):
    return np.asarray(Image.open(path).convert("RGB"), dtype=np.int16)


def score(a, b):
    """Fraction of pixels whose max per-channel difference exceeds CHANNEL_TOL.

    Accepts paths or arrays. Identical images score exactly 0.0 -- but note the
    converse does not hold: 0.0 means "no pixel differs by more than
    CHANNEL_TOL", not "the images are identical". See ORACLE.md addendum 3.
    """
    A = a if isinstance(a, np.ndarray) else load_rgb(a)
    B = b if isinstance(b, np.ndarray) else load_rgb(b)
    if A.shape != B.shape:
        raise ValueError(f"dimension mismatch: {A.shape} vs {B.shape}")
    d = np.abs(A - B).max(axis=2)
    return float((d > CHANNEL_TOL).sum()) / (A.shape[0] * A.shape[1])


def raw_differing(a, b):
    """Count of pixels differing at all, ignoring CHANNEL_TOL. Diagnostic only."""
    A = a if isinstance(a, np.ndarray) else load_rgb(a)
    B = b if isinstance(b, np.ndarray) else load_rgb(b)
    d = np.abs(A - B).max(axis=2)
    return int((d > 0).sum()), int(d.max())


def render_many(jobs, extra_css=""):
    """jobs: list of (html_path, png_path). One browser process for the batch.

    extra_css is only ever used by the calibration positive control; pages are
    otherwise rendered with nothing beyond FREEZE_CSS.
    """
    from playwright.sync_api import sync_playwright

    with sync_playwright() as p:
        browser = p.chromium.launch()
        try:
            page = browser.new_page(viewport=VIEWPORT, device_scale_factor=1)
            for src, out in jobs:
                page.goto(Path(src).resolve().as_uri())
                page.add_style_tag(content=FREEZE_CSS + extra_css)
                page.evaluate("document.fonts.ready")
                Path(out).parent.mkdir(parents=True, exist_ok=True)
                page.screenshot(path=str(out))  # viewport only, never full_page
        finally:
            browser.close()
