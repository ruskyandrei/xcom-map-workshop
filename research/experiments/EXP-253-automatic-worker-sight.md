# EXP-253 · Correcting uneven sight in an ordinary viewer job

28 December 2026 · Windows EW with LWR 3.00.02 · F-1066

[EXP-252](EXP-252-live-viewer-sight.md) changed specific viewer entries
or sight faces. Here the question was whether a normal move can update
sight on an arbitrary part of a map without a list of positions. A second
question was how much extra work a viewer refresh would take.

## Method

Used the [hidden battle procedure](../../tools/skills/game-test/SKILL.md)
and a private diagnostic DLL. The game's original eight sight tasks still
ran the [native walk](../native/line-of-sight.md). Each completed octant
then checked its own results **before** they returned to the game's merge.
The game continued to publish the observer map, update visibility and
choose targets. Enabling or disabling the experiment requested one normal
refresh. Later moves needed no command to correct the sight calculation.

Start with the default eye and supported destinations on other layers
inside the viewer's range. Use the floors below the eyes. Test +96, +80
and +112 above both supports, in both directions. A single ray supporting
the original decision is enough to keep it. Six opposing results can set
the default source bit and current high byte, or remove just that bit.
Other source bits stay intact. No occupant is required at the destination.

* The live variant used the game's own single-thread option and type-4
  traces against current collision. It used the same DLL on three maps.
* A parallel variant left scheduling alone. Workers read a bounding volume
  hierarchy of sight collision exported from the base package, plus
  support heights and viewer identities captured at a quiet point. It
  also restricted default rays to the native signed octant, excluding
  padding that may be present for leans. No worker queried live actors
  or physics. The exported geometry contains no sight answers.
* The harness supplied the test placements separately. Neither solver
  contains a roster of maps, special target pairs or edited terrain faces.
  The temporary Commercial Alley control stream from EXP-251 exposed the
  curb problem throughout both halves of each comparison.

## What changed in a battle

| Scene | Original | Automatic with live traces |
|---|---|---|
| Snow Outpost v5, lower stair to landing | Neither sees, no shot | Both see, 100% hit / 56% crit |
| Commercial Alley, road to sidewalk | One way, 26% / 0% | Both see, 76% / 50% |
| Alley, shot through roof lip | One way, 100% / 51% | Neither sees, no shot |
| Alley, oblique past that lip | Both see, 53% / 50% | Unchanged |
| Farm, (44,49,0) to (56,45,1) | Neither sees | Both see, 34% / 34% |
| Farm, (40,20,0) to (30,27,2) | Both see through a solid obstruction | Neither sees |

The key pairs were stationary when the policy changed. Switching back
reproduced the original stair, street and Farm outcomes. On the street
the target's cover remained 2. Its sight back to the observer changed
from 0xFF00 to 0xFF01. The full-cover penalty disappeared and the
flanking bonus appeared. Both the current and preview checks agreed.

On Snow the uphill result changed in octants 5 and 7, the reverse in
0 and 2. After exchanging positions an ordinary walk down the stair
produced new corrections at three successive tiles. The adjacent shot
was 100% / 77%. Under the landing both stayed hidden. On its turn the
alien armed overwatch. A confirmed move produced one reaction shot at
82%, a hit for four damage, and a completed two-tile move.

The parallel version also restored the uphill shot and the street
flank. It kept the underside and roof shot hidden and the
oblique open, with both live and preview flank flags correct.

## A useful failure on Farm

The mixed line stayed hidden, the open and level lines stayed clear,
and an existing 0x10 peek still gave 76% / 50% despite blocked direct
rays. At (64,55,2) to (56,62,1) both direct lines were blocked. Neither
unit saw the other in stock. The first version gave sight only to the
alien. Both central eye words still lacked a source bit. A destination
can be sampled as another unit's lean. Preserving the original source
bits alone does not restore the missing lean in the other direction.

A separate parallel test considered only lateral origins enabled by
the native job. Its new checks can add missing peek bits. They leave
working origins intact. At that north-facing cover point, 0x4C00 became
0xFF08, with only the right peek supplying sight. Both lists became
positive and the soldier had 55% / 50%. All six direct rays remained
blocked. The existing left peek still worked at 76% / 50%. This was a
targeting check. The selected firing animation was not tested.

On the obstruction repeat with the lean build the target had cover
0x202 instead of zero. The soldier still had no shot. The alien saw
out via 0x08. The fixed snapshot retained that bit if already present
and did not add it in a replay with the bit absent. There was no
matched stock observation at 0x202, so this direction is unresolved.

## Performance

These are wall-clock milliseconds from queueing one registered viewer
to draining the solver in the running game. This debug-style measurement
includes waiting and merging. It excludes preparation, log output and
drawing. Some registered viewers occupy the same tile or are helpers.
Rotate the six mode orders, discard six warm-up blocks per viewer and
compare only complete triples. Three incomplete live Snow blocks were
excluded. The middle control uses the stock single-thread route in the
live tests and an instrumented pass-through in parallel tests.

| Battle | Matched triples | Stock | Middle | Automatic | Paired extra |
|---|---:|---:|---:|---:|---:|
| Live Snow | 45 | 1.18–1.88 | 3.46–6.51 | 19.99–40.10 | 18.05–38.98 |
| Live Alley | 48 | 1.62–2.06 | 2.90–3.48 | 9.30–10.31 | 7.70–8.25 |
| Live Farm | 48 | 3.17–3.63 | 10.25–12.79 | 17.78–18.52 | 14.12–15.45 |
| Parallel Snow | 144 | 1.03–4.87 | 1.05–4.87 | 1.13–5.31 | 0.08–0.43 |
| Parallel Alley | 144 | 1.58–5.76 | 1.58–5.71 | 1.65–5.83 | 0.05–0.08 |
| Parallel Farm with leans | 144 | 2.52–6.61 | 2.51–6.60 | 2.61–6.69 | 0.05–0.09 |

Each range spans the medians for the sampled viewers. Paired extra is
the median difference against stock for the same viewer and block.
Over 288 matched
parallel triples on Snow and Alley the median extra was 0.115 ms,
with p95 of 0.551 ms. The separate Farm lean test added
0.071 ms median and 0.292 ms p95 over 144 matched triples. A move can refresh several viewers many times.
These numbers cannot be converted directly into FPS or turn length.

## Limits

* After a stationary switch on Snow the hidden-enemy label could disagree
  with the rendered target. The parallel test found the alien seen and
  team-seen with hiding false. A tracker refresh reported one active,
  zero hidden and removed the stale label without a move. This leaves
  full fog history, activation, memory and AI scoring open.
* In a separate static replay of 210,045 distinct supported pairs across
  five maps, 567 cross-layer pairs had one-way default sight. The rule
  made 160 mutual and 69 hidden. It retained 338 mixed disagreements.
  It also opened 2,233 pairs previously blocked both ways and closed
  810 previously clear both ways. Those changes require review. The
  replay measures how often a decision changes, with no accuracy claim.
* The result still comes after native wall and floor marking. A complete
  solution needs per-origin decisions before those writes, matching
  direct queries, and fresh collision after streaming or destruction.
  The snapshot test did not implement automatic updates to collision or
  newly registered viewers. Keep existing map workarounds for now.

The game executable was byte-identical throughout. The lab driver quit
normally and all recorded setup, save, package and helper checks matched
after each session. No change to the editor or game is distributed here.
