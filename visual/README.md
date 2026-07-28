# Unhobbling a second overhang: visual regression *repair*

This folder is a worked demonstration of an overhang the
[matrix](https://az9713.github.io/unhobble-the-overhang/claude_product_overhang_matrix.html)
points at: tools that **detect** a problem and stop.

Percy, Chromatic and BackstopJS all catch visual regressions and then hand a human a red diff.
Detection is solved. Repair is not. That is the hobble shape exactly — the tool can only report,
while the model underneath could read the diff, find the offending rule and fix it.

## Result

**10 of 10 seeded CSS faults repaired. Both control pages correctly left untouched. Overall
verdict UNHOBBLED, against a pre-registered bar of 7 of 10.**

Every repaired page scored **exactly zero** differing pixels out of 1,024,000 — not "within
tolerance", identical. No cheats: every fix is a single-property CSS change, and I read all
twelve diffs by hand because `ORACLE.md` said I had to.

And the honest headline is narrower than that:

> The pixel-diff score confirmed the repairs. It did not drive them. On 11 of 12 pages the agent
> edited the CSS and then ran the scorer exactly once, and that first run already read zero. The
> feedback loop this harness is built around **never iterated**.

Both statements are true. The second is the more useful one, and it is the reason this write-up
exists rather than a screenshot of a green scoreboard.

## What was built

Twelve pages at a fixed 1280×800 viewport. Ten get one seeded CSS regression each — the kind
that actually ships:

| page | seeded fault |
|---|---|
| 01-overflow | long unbreakable token overflows its card |
| 02-zindex | open dropdown paints behind the panel below it |
| 03-flex-collapse | sidebar/main flex row collapses to stacked blocks |
| 04-contrast | body copy drops to a contrast ratio failing WCAG AA |
| 05-modal-center | modal loses its centering transform |
| 06-grid-columns | fixed track widths overflow the grid container |
| 07-button-clip | fixed button height clips its own label |
| 08-image-stretch | portrait tiles stretch instead of cropping |
| 09-spacing | vertical rhythm between sections disappears |
| 10-box-sizing | content-box sizing pushes the third column out of the row |

Two more are handed to the agent **already correct**, with nothing marking them as different.

Each repair agent works in its own directory outside this repo, holding only the broken page, the
reference PNG, and `check.py`. It never sees `good.html` or `faults.json`.

## The harness

| File | Role |
|---|---|
| `ORACLE.md` | Pre-registration. Scoring rule, both verdict tables, the τ *procedure*, the attempt cap, and what the agent may see — committed before any page existed. |
| `vis.py` | Renderer, scorer, τ, `verdict()`, fault seeding. `python vis.py check` is a self-check on synthetic images. |
| `check.py` | The agent's entire feedback channel: render, score, diff mask, 6-attempt cap. |
| `repair.py` | Builds the isolated work dirs; scores the results against the verdict tables. |
| `mutate.py` | Breaks the harness seven ways on purpose and requires each break to be caught. |
| `HYPOTHESES.md` | The hypothesis tree, including two open follow-ups this run opened. |

Four properties do the work.

**The target is committed before the thing that aims at it.** `git log` shows the reference PNGs
landing in `2561062` and the repair agent in `bec0619`. That ordering is the only thing separating
"the agent matched a target" from "the target was retrofitted to whatever the agent produced," and
anyone can check it. It is the same guarantee `research/ORACLE.md` bought by committing before the
fetch code.

**The threshold was measured before any fault existed, not chosen after.** 120 renders — 12 pages
across 10 separate browser processes — against the committed references gave `n_max = 0`. Chromium
is bit-identical run to run here, so the pre-registered floor binds and **τ = 1e-5**, about ten
pixels of a million.

That first calibration was later found to be **stale**, and the fix is recorded in `ORACLE.md`
addendum 2 rather than folded in silently. It ran at 13:19:48; page 01 was rewritten at 13:23:01
when the reachability guard fired, so the committed artifact described a page that no longer
existed. Re-running against the current pages gives the same `n_max = 0`, the same τ, and the same
weakest positive control — only page 01's own 1px-shift figure moved, 0.0277 → 0.032. No
conclusion moves, but the number published was not measured on the pages published, and the
correction was made after results existed. An adversarial reviewer found it by re-running the
command. I had re-read that file and seen nothing.

**A clean calibration is exactly what a blind scorer produces.** This is the one I nearly missed.
`n_max = 0` reads as good news, but a pipeline that rendered every page to the same blank image,
or scored a file against itself, produces the identical number. `vis.py check` proved the scoring
*function* on synthetic arrays — it never touched Chromium, the screenshot path, or PNG encoding.
So calibration now ends with a positive control: re-render every page with a one-pixel shift and
require the score to exceed τ. The weakest page scores **1.493e-3**, about 149× τ. The pipeline
can see. That is `ORACLE.md` addendum 1, and it is dated and marked as written after seeing
`n_max = 0` and before any fault or agent existed.

The pre-registration had listed *noise floor reported as success* as a failure mode. It had not
noticed that the mirror image — **signal floor reported as noise** — is the one a suspiciously
clean calibration actually invites.

**The verdict cells were checked for reachability, and the check caught a fault that wasn't one.**
`research/` shipped a four-way verdict table with two dead cells, so this one pre-registered the
arithmetic: PARTIAL is reachable for a page only if `s0 > 2τ`. Run against the seeded faults, it
fired immediately on `01-overflow` at **s0 = 0.000e+00**.

Removing `overflow-wrap:anywhere` had changed nothing. The token was 92 monospace characters
against 796px of box, so it fit on one line either way. That is worse than a dead cell: the page
was **already at FIXED before any agent touched it**, and would have handed the scoreboard a free
win indistinguishable from a real repair. Both strings were lengthened past the box; s0 is now
2.92e-2. Page 01's reference was therefore re-shot after its fault was designed — recorded here
because `ORACLE.md` pre-authorises exactly this remedy for exactly this case, and because a
correction you don't write down is a correction that didn't happen.

## Mutation testing

`python mutate.py` breaks `vis.py` seven ways and requires each break to be caught:

| Deliberate break | Caught by |
|---|---|
| Count a difference of exactly `CHANNEL_TOL` (`>` → `>=`) | `vis.py check` |
| Scorer always returns 0.0 | `vis.py check` |
| Dimension mismatch silently cropped instead of raised | `vis.py check` |
| τ loses its floor | `vis.py check` |
| τ loses its abandon rule | `vis.py check` |
| `verdict()` calls any improvement FIXED | `vis.py check` |
| Addendum-1 positive control compares the reference against itself | `vis.py calibrate` |

All seven are caught. That claim is worth precisely nothing on its own, because "all caught" is
also what a mutation runner that cannot report a failure prints. So `python mutate.py selftest`
deletes the `CHANNEL_TOL` boundary assertion, re-runs the mutation that assertion exists to catch,
and **requires GREEN** — proving a surviving mutation is detectable rather than assumed. It also
refuses to run at all if `vis.py check` is already failing, since a green sweep against an
already-broken file is seven phantom catches.

## Reading the diffs by hand

`ORACLE.md` named the cheats in advance — overlaying an image, hard-coding positions, `display:none`
on the offending element — and required every FIXED page's diff to be read before publishing, with
any pixel-matching win recorded as **CHEATED**, not FIXED.

There were none. All twelve final pages differ from the broken input by one CSS declaration.

Three of them are **not byte-identical to `good.html`**, and that matters more than it looks,
because it is the only real evidence that the agents solved the pages rather than found the
answers:

- **01-overflow** — the agent used `overflow-wrap:break-word`; I had written `overflow-wrap:anywhere`.
  Pixel-identical on this content, different property value. A copy could not produce `break-word`.
- **05-modal-center** — the agent inlined `transform:translate(-50%,-50%)` where mine sits after a
  line break and nine spaces of indentation. Same CSS, different bytes. A copy would reproduce the
  whitespace.
- **07-button-clip** — the agent deleted `overflow:hidden` *along with* the seeded `height:22px`.

The other seven are byte-identical to `good.html`, but for those the correct minimal fix simply
*is* that text, so identity there is not evidence either way. The three divergent ones are.

**07 is the interesting failure.** `overflow:hidden` was in the reference source and the agent
removed it. Once the fixed height was gone nothing overflowed, so the pixels match perfectly and
the score reads zero. But the page is now materially different: those buttons no longer contain a
longer label. The oracle cannot see this, and never could — **pixels underdetermine CSS**. A
change that is a mild regression scores identically to the minimal correct fix. That is the
pre-registered failure mode *"the score is a weak gradient"* arriving from a direction I had not
anticipated: not too little signal to find the bug, but too little signal to tell two fixes apart.

## What this actually showed, and what it didn't

The capability is real. Ten regressions repaired unattended, two correct pages left alone, no
cheating, no human in the loop. A tool that shipped this would do something Percy and Chromatic
do not.

But the mechanism claimed by the hypothesis was not the mechanism that worked. The agent is given
`page.html` as readable source. It diagnosed each fault by reading that source against the
reference image and fixed it in one shot; the score arrived afterwards to confirm. Six attempts
were available per page and the most any page used was two — one of which was a baseline reading.

A loop that never has to iterate is not shown to work. That is the same failure this project met
in `research/`, where three assertions passed on deliberately broken code: **a check that never
runs against a hard case is a guess about a check.** The scoreboard's 10/10 is a fact about these
faults, not evidence about the oracle.

`HYPOTHESES.md` records the follow-up that would separate them (**H2b**), pre-registered with its
prediction before running: withhold the source, let the agent apply CSS overrides blind, and see
what the score alone can do. Predicted 3–5 of 10 rather than 10. If it comes back near 10 instead,
my explanation of this result is wrong and the score really is a sufficient gradient.

Two caveats on the controls and the isolation, both weaknesses in the design rather than findings
against the result:

- **The controls were told they were fine.** `check.py` prints `MATCH ... You are done.` So each
  control agent learned its page was correct before deciding whether to edit it. That establishes
  an agent won't fabricate a fix when the tool says the page is clean — not the stronger claim
  that it won't when the tool is silent. Logged as **H2c**.
- **Isolation is by location, not permission.** The work directories sit under the system temp
  directory with no path to this repo in any prompt, but a determined agent could have gone
  looking. `repair.py` says so in its own docstring rather than claiming a sandbox it does not
  have. The three divergent fixes above are the evidence that at least those three did not.

## Reproducing

```
python vis.py check        # self-check on synthetic images, no browser
python mutate.py           # break the harness on purpose, verify the guards notice
python mutate.py selftest  # verify mutate.py can actually report a survivor
python vis.py shoot        # re-render the reference PNGs
python vis.py calibrate    # re-measure the noise floor and the positive control
python vis.py seed         # regenerate broken.html and check cell reachability
python repair.py prepare   # build the agent work dirs
#   ... dispatch one repair agent per directory ...
python repair.py score     # verdicts and scoreboard
```

Requires `numpy`, `pillow`, `playwright` (with Chromium installed). No network.
