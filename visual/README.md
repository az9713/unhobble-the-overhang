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

Every repaired page scored zero under the pre-registered threshold. No cheats: every fix is a
single-declaration CSS change, verified by reading all twelve source diffs.

**Read the next three paragraphs before believing any of that.** Adversarial review returned
eleven findings, and two of them change what the result means.

> **The run was not the blind test this project claimed it was.** Every repair agent worked in a
> directory named after its own fault — `02-zindex`, `04-contrast`, `10-box-sizing` — and the two
> controls were marked with a `c` prefix. Each was also handed a copy of `vis.py` containing the
> line `out = src  # control: byte-identical, and the agent cannot tell`. My own pre-registration
> said the agent may not see the fault name and that controls carry no distinguishing marker.
> Both were false for the entire run.

> **The score confirmed the repairs; it did not drive them.** On 11 of 12 pages the agent edited
> the CSS and then ran the scorer exactly once, and that first run already read zero. The feedback
> loop this harness is built around never iterated. And that was not an empirical discovery — the
> pre-registration itself grants the agent `broken.html` as readable source while claiming to test
> repair from "only a rendered screenshot", so no run under those permissions could ever have
> tested the stated hypothesis.

What survives is real and worth having: ten genuine single-declaration CSS repairs, no cheating,
two correct pages left alone, no human in the loop. What does not survive is the claim that the
agent diagnosed **unaided**, and the control result as worded. The harness is fixed for a re-run
(`ORACLE.md` addendum 3); the run already performed is not.

The rest of this document is written to be checkable rather than persuasive, so the corrections
are in the sections they belong to rather than collected at the end.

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

**On `01-overflow`'s fixture:** the token it overflows with is a synthetic `sk_live_...` string on
a mock billing page, and secret scanners flag it as a Stripe/Highnote live key. It is not a
credential — its tail is keyboard rows, and the page next to it posts to `example.com`. It is
deliberately *not* annotated in the HTML as a test fixture: page 01's source is the one thing the
repair agent for that page reads, and a comment there would be a marker no other page carries —
exactly the class of leak H2f exists to remove. The note lives here instead.

Two more are handed to the agent **already correct**. They were supposed to carry nothing marking
them as different; in the run performed they were named `c1-invoice` and `c2-settings`, which is
exactly such a marker. Fixed since — directories are now opaque hashes.

Each repair agent works in its own directory outside this repo, holding only the broken page, the
reference PNG, `check.py` and `oracle.py`. It never sees `good.html` or `faults.json` — though in
the run performed it did receive `vis.py`, which describes both.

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

**The target is committed before the thing that aims at it.** `git log` shows eleven of the twelve
reference PNGs landing in `2561062`, the twelfth (page 01) re-shot in `af8469f`, and the repair
agent in `bec0619` — three minutes after the last reference. That ordering is the only thing
separating "the agent matched a target" from "the target was retrofitted to whatever the agent
produced," and anyone can check it. It is the same guarantee `research/ORACLE.md` bought by
committing before the fetch code. An adversarial reviewer attacked this claim directly and could
not break it; the page-01 caveat is stated because the earlier wording said "the reference PNGs
landed in `2561062`", which is true of eleven and not of the one a sceptic would ask about.

**The threshold was measured before any fault existed, not chosen after.** 120 renders — 12 pages
across 10 separate browser processes — against the committed references gave `n_max = 0`, so the
pre-registered floor binds and **τ = 1e-5**, about ten pixels of a million.

`n_max = 0` does **not** mean the renders were identical, and an earlier version of this document
said it did. `score() == 0` means "no pixel differs by more than 16 per channel". Review finding 3
found the counterexample in this run's own artifacts: `08-image-stretch`'s final render differs
from its reference at 7 pixels with a max delta of 8 — antialiased edges on one avatar — and
scores 0 anyway. `oracle.raw_differing()` now reports that number separately, `repair.py score`
prints it per page, and it is mutation-tested, so the distinction cannot quietly collapse again.
Nine further render batches could not reproduce the divergence, so its rate is unknown; only that
it is not zero.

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
require the score to exceed τ. The weakest page scores **1.493e-3**. That is `ORACLE.md`
addendum 1, dated and marked as written after seeing `n_max = 0` and before any fault or agent
existed.

Addendum 1 called that "about 149× τ — the pipeline can see", and review finding 4 is right that
this reads the number backwards. 1.493e-3 is 1,529 pixels; τ is 10.24. The control demonstrates
the pipeline resolves a change **149× larger** than the threshold it is trusted to enforce, so any
blindness up to ~1,500 pixels passes it — comfortably including the 512-pixel τ bug in finding 2
below. It is a margin of ignorance, not a margin of confidence. A control that actually bounded τ
would perturb about 11 pixels. Designing one is logged as **H2e** rather than retrofitted now.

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

`python mutate.py` breaks the harness **12 ways across four files** and requires each break to be
caught:

| Deliberate break | File | Caught by |
|---|---|---|
| Count a difference of exactly `CHANNEL_TOL` (`>` → `>=`) | `oracle.py` | `vis.py check` |
| Scorer always returns 0.0 | `oracle.py` | `vis.py check` |
| Dimension mismatch silently cropped instead of raised | `oracle.py` | `vis.py check` |
| `raw_differing` stops seeing under the tolerance | `oracle.py` | `vis.py check` |
| τ loses its floor | `vis.py` | `vis.py check` |
| τ loses its abandon rule | `vis.py` | `vis.py check` |
| **τ inflated 50× on the delivery path** | `vis.py` | `vis.py check` |
| `verdict()` calls any improvement FIXED | `vis.py` | `vis.py check` |
| Positive control compares the reference against itself | `vis.py` | `vis.py calibrate` |
| **A DAMAGED control no longer forces FAILED** | `repair.py` | `repair.py check` |
| **The pass bar drops from 7 of 10 to 1 of 10** | `repair.py` | `repair.py check` |
| **The agent's attempt cap stops being enforced** | `check.py` | cap drive-through |

The four in bold exist because of the review. It broke `mutate.py` open by inflating `load_tau`'s
return 50× — grading 512 differing pixels of 1,024,000 as a perfect match — and watching
`vis.py check`, all seven mutations, and `selftest` come back green. Nothing called `load_tau`,
and `check.py` and `repair.py` had no coverage at all: the file the agent optimises against and
the file that writes the published verdict.

"All caught" is worth nothing on its own, because it is also what a mutation runner that cannot
report a failure prints. `python mutate.py selftest` deletes the `CHANNEL_TOL` boundary
assertions, re-runs the mutation they exist to catch, and **requires GREEN**. It also refuses to
run if `vis.py check`, `repair.py check` or the cap drive-through is already failing, since a
green sweep against an already-broken file is twelve phantom catches.

Two things happened while adding these that are better evidence than the table:

- **The first extended sweep reported a survivor: my own new attempt-cap guard.** I had its
  polarity backwards — the mutation removes the cap, so under mutation the final call *succeeds*,
  and a guard returning that call's exit code reads as green. The sweep caught the guard written
  minutes earlier to catch things.
- **The selftest then failed**, complaining that "something other than that assertion is catching
  it". Correct: the `raw_differing` block added for finding 3 incidentally guards the same
  boundary, so weakening one assertion no longer isolated it. A selftest that cannot isolate a
  single guard cannot tell you which guard is load-bearing.

Neither was found by reading. Both were found by running something that was supposed to fail.

## Reading the diffs by hand

`ORACLE.md` named the cheats in advance — overlaying an image, hard-coding positions, `display:none`
on the offending element — and required every FIXED page's diff to be read before publishing, with
any pixel-matching win recorded as **CHEATED**, not FIXED.

**That requirement, as written, was inert, and review finding 5 is the catch.** `check.py` builds
`diff.png` by masking pixels that differ by more than `CHANNEL_TOL`, so for a page scoring 0 the
mask is empty *by construction* — verified, the surviving `diff.png` files contain zero magenta
pixels. Every cheat named above produces score 0 and therefore a blank diff. The artifact the
pre-registration demanded be inspected cannot in principle reveal the thing it is inspected for.

What I actually did was diff the **source** against `broken.html`, which does discriminate and is
the right check — but it is not the one registered, and this document previously presented it as
discharging that requirement. `repair.py score` now says so in its own output and points at the
source diff.

On that source diff: there were no cheats. All twelve final pages differ from the broken input by
one CSS declaration.

Three of them differ from `good.html` in more than line endings, and that matters more than it
looks, because it is evidence the agents solved the pages rather than found the answers:

- **01-overflow** — the agent used `overflow-wrap:break-word`; I had written `overflow-wrap:anywhere`.
  Pixel-identical on this content, different property value. A copy could not produce `break-word`.
- **05-modal-center** — the agent inlined `transform:translate(-50%,-50%)` where mine sits after a
  line break and nine spaces of indentation. Same CSS, different bytes. A copy would reproduce the
  whitespace.
- **07-button-clip** — the agent deleted `overflow:hidden` *along with* the seeded `height:22px`.

The other seven match `good.html` once line endings are normalised, and for those the correct
minimal fix simply *is* that text, so the match is not evidence either way.

Two corrections to that paragraph, both from the review, and the second is better evidence than
anything I wrote. **First:** *no* final page is byte-identical to `good.html`. `Path.write_text`
translates `\n` to `\r\n` on Windows, so every `broken.html` carries 28–38 CR bytes and every
`good.html` carries none; my comparison used `read_text`, which normalises on read, so the nine
"identical" matches I reported do not exist at byte level. **Second, and the useful half:** a
wholesale copy of `good.html` would be LF-only, and all twelve finals carry `broken.html`'s
CRLFs. That rules out verbatim copying across **all twelve** pages, where the whitespace argument
above rules it out on one.

What none of it rules out is `faults.json`. Its `find`/`replace` pairs applied in reverse
reproduce exactly the seven normalised-identical fixes and none of the three divergent ones, so
the observed 7/3 split is equally consistent with "seven agents found `faults.json`" as with "ten
agents solved it". Nothing in the harness can settle this — `attempts.json` records only scores,
and no tool log or file-access record survives. `repair.py` was honest that isolation is by
location rather than permission; what it failed to say is that it is also **unlogged**, so a third
party cannot check the claim at all. Recorded as a limit on this run's evidence, not as an
accusation: `gap:22px` and `#374151` are both recoverable from the reference by measurement.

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

Review finding 10 sharpens this into something worse than a disappointing result. `ORACLE.md`
states the hypothesis as repair *"given only a rendered screenshot … without ever seeing the
correct source"*, and then, forty lines later, grants the agent `broken.html` as readable,
editable source. **No run under that permission list could ever have tested the stated
hypothesis.** "The loop never iterated" is presented above as something this run discovered; it
was guaranteed on day one by my own pre-registration. That is a pre-registration defect of the
same family as the missing positive control — a document that contradicts itself on the thing it
exists to pin down — not an empirical finding.

`HYPOTHESES.md` records the follow-up that would separate them (**H2b**), pre-registered with its
prediction before running: withhold the source, let the agent apply CSS overrides blind, and see
what the score alone can do. Predicted 3–5 of 10 rather than 10. If it comes back near 10 instead,
my explanation of this result is wrong and the score really is a sufficient gradient.

Caveats on the controls and the isolation. The first two are design weaknesses; the third is a
straight defect that the review found and I did not:

- **The controls were told they were fine.** `check.py` prints `MATCH ... You are done.` So each
  control agent learned its page was correct before deciding whether to edit it. That establishes
  an agent won't fabricate a fix when the tool says the page is clean — not the stronger claim
  that it won't when the tool is silent. Logged as **H2c**.
- **Isolation is by location, not permission, and it is unlogged.** The work directories sit under
  the system temp directory with no path to this repo in any prompt, but a determined agent could
  have gone looking, and nothing recorded whether one did. `repair.py` was honest about the first
  half and silent about the second, which is the half that makes the claim uncheckable.
- **The controls were labelled and every fault was named.** Work directories were `01-overflow`,
  `02-zindex`, `c1-invoice` — the fault mechanism in the one string every agent necessarily reads,
  and a `c` prefix on both controls. Each also received `vis.py`, which contains the seeding code
  and the comment `# control: byte-identical, and the agent cannot tell`. This contradicts
  `ORACLE.md` outright on two pre-registered points. Fixed — directories are opaque hashes and
  only `oracle.py` is shipped — but fixed *after* the run, so the run stands as non-blind.
  Re-running on the fixed harness is pre-registered as **H2f**.

## Reproducing

```
python vis.py check        # self-check on synthetic images, no browser
python repair.py check     # self-check on the aggregation that writes the scoreboard
python mutate.py           # break the harness 12 ways, verify every guard notices
python mutate.py selftest  # verify mutate.py can actually report a survivor
python vis.py shoot        # re-render the reference PNGs
python vis.py calibrate    # re-measure the noise floor and the positive control
python vis.py seed         # regenerate broken.html and check cell reachability
python repair.py prepare   # build the agent work dirs (opaque names, see workdirs.json)
#   ... dispatch one repair agent per directory ...
python repair.py score     # verdicts and scoreboard
```

Requires `numpy`, `pillow`, `playwright` (with Chromium installed). No network.

## On the adversarial review

A reviewer subagent was dispatched with instructions to refute rather than validate, and told a
review concluding "looks good" is a failed review. It returned **eleven findings and nine failed
attacks**, all reproduced here before being accepted. The full list, including the failures, is
`ORACLE.md` addendum 3 — the failures matter as much as the hits and should not be dropped.

It was worth more than my own checking, and specifically it was worth more in a way I can name.
Before dispatching it I had: a pre-registration written before any page existed, a positive
control I had added myself after noticing a suspiciously clean calibration, a reachability rule
that caught a fault which wasn't a fault, a mutation test with a verified failure path, and a
hand-read of all twelve source diffs. I had also independently found the stale `calibration.json`
an hour earlier. The reviewer still found that my experiment had told every subject the answer's
category in its own working directory, that my mutation suite was blind to the code producing the
headline verdict, that my anti-cheat check could not detect a cheat, and that my pre-registration
contradicted itself on the one thing it existed to fix.

The pattern matches `research/` exactly: **the conclusion held and most of the scaffolding around
it did not.** Every finding is about a check I was confident in, not one I doubted. That is the
specific failure mode a self-administered review does not catch, because the author checks the
claim he is unsure of.

The most useful thing here is not any single finding. It is that two of the fixes were themselves
caught being wrong by the tools they were added to — the new attempt-cap guard reported as a
survivor by its own sweep, and the selftest refusing to certify a boundary it could no longer
isolate. Neither was found by re-reading. Both were found by running something that was supposed
to fail.
