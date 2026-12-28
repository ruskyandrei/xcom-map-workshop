# EXP-255 · Building and refreshing sight collision in a running battle

28 December 2026 · EW with LWR 3.00.02, Windows x86 · F-1067 and F-1068

[EXP-253](EXP-253-automatic-worker-sight.md) showed that eight normal
sight workers could use an immutable collision index. It used base-map
geometry exported before the test. Could the game supply the geometry
on load and replace it as the map changed?

## Experiment

A private diagnostic DLL used the loaded collision octree. Its first
snapshot was automatic during tactical initialization, before the first
command. All runs used the [hidden battle procedure](../../tools/skills/game-test/SKILL.md).
No map geometry file was supplied. The executable stayed unchanged.
A switch in the test harness controlled whether the sight workers used
the snapshot so that both policies could be compared in one battle.

On the game thread, collect the active owners and apply the sight
filters. Copy supported collision and world transforms, the actual
support heights and the roster. The parallel jobs read only the copied
data. Each finished octant still returns to the normal EW merge. The
default and permitted lean checks come from EXP-253.

The first build used one tree and rebuilt it after a change. The second
indexed individual components, reusing immutable trees for unchanged
objects. A separate top-level tree covers those components. The last
variant also checks fragment lists whose length shrank or reached zero
and withdraws the correction on a failed capture.

## The bus shelter

Used Commercial Alley EWI with the same temporary car-flank control as
EXP-253. First checked that stock still gave 26% hit / 0% crit at the
curb and the DLL gave 76% / 50%. Then put the soldier at (12,54,0) and
the Sectoid at (17,41,1). Neither had cover. Both directions hit the
same plastic side panel, destructible actor 309.

A single blast at the shelter took its health from 50 to zero and
disabled its collision. No unit moved. The DLL noticed one removal,
built a replacement from the remaining 509 components, and requested
six native viewer refreshes before the next command. The first
post-blast operation read the result. There was no forced visibility
command, reselection or new placement between the blast and that read.

| Same positions | Six physical traces | Eye words | Gameplay |
|---|---|---|---|
| Before, DLL active | Blocked | 0x4C00 / 0x0000 | Neither sees |
| After, DLL active | Clear | 0xFF01 / 0xFF01 | Both see, 20% hit / 20% crit |
| After, back on stock | Clear | 0x4C00 / 0x0000 | Neither sees, no target |

The last comparison matters. Destruction really removed the physical
obstruction. Recomputing with ordinary sight alone still lost the shot.
The small LWR hidden-enemy label could again lag the shot screen.

A second comparison on Snow Outpost removed a tree in front of a
stationary pair. All six rays opened. The DLL kept 736 component
trees, refreshed two floor entries and produced mutual sight and
a 13% shot. There was no matched stock replay after that blast.

On a later Alley run, all six checks from (55,14,0) to (42,18,5)
hit fractured actor 30. The blast broke chunks 4 through 8. The same
actor stayed registered and collision stayed enabled. One component
was rebuilt and 522 retained. The shot opened at 13% / 13%. With the
target moved to (42,12,5) the undamaged portion still stopped every
ray. Both units were hidden again. A separate Farm check restored
the ramp shot at 34% / 34%.

## Measurements

The first build took 19.665 ms to load collision and 19.497 ms to
rebuild it after the bus shelter blast. A separate offline triangle
test exposed a sign error on one winding in that build. It was corrected
for the following measurements. The second build captured the Alley
in 12.980 ms. On removal it reused all 509 surviving components, rebuilt
the top level and refreshed heights in **0.802 ms**.

| Run | First build | Mean unchanged check | Changed snapshot | Median extra per viewer | p95 extra |
|---|---:|---:|---:|---:|---:|
| V5 Alley · panel | 12.980 | 0.288 | 0.802 | 0.106 | 0.312 |
| V5 Snow · tree | 9.329 | 0.774 | 1.581 | 0.151 | 0.668 |
| V6 Alley · fracture | 12.963 | 0.496 | 1.300 | 0.111 | 0.347 |
| V6 Farm | 16.777 | 0.617 | — | 0.083 | 0.706 |

All times are milliseconds. The first build is one observed snapshot,
excluding map loading itself. A change cost includes capture, publishing
and replacing the old data. It excludes the wait until the check and
the resulting viewer refreshes. The idle checks were requested about
every 60 ms and included a floor comparison about twice per second.
An unchanged scan cannot be charged to every refresh or every frame.

The two right columns compare a drained viewer job with stock at the
same position. Time the queue, wait and merge. Rotate all six orders
of stock, instrumented pass-through and automatic modes, discard six
warm-up blocks and retain matched triples. Across 576 triples the pooled median
extra was 0.117 ms and the 95th percentile was 0.576 ms. These are
fixed-scene timings. Actual motion and turn time depend on the number
of viewers and the scheduler.

## A separate blocked lean on TruckstopPlus

A later control in the abduction variant checked a soldier on the
sidewalk at (12,20,0) against a Sectoid beside the van at (5,34,0).
Neither saw the other on stock or with the automatic height correction.
Here both supports are on the same grid layer. The road is 16 units
lower and a step to (11,20,0) is legal. Stock gave a 5% shot when the
soldier moved onto that road tile.

The full-cover air conditioner blocked the center line. The two
lateral checks were clear. A fitting clipped the right-hand forward
probe by just 0.169 game units. The engine therefore gave the sidewalk
no right lean. The alien already had a step-out by the van.

A diagnostic pass tested single-face high cover with no existing
step-out and a small change of support height. It required the lateral
checks to pass, the forward probe to fail at 68 and succeed at each
integer offset from 69 through 96, and matching ground at 69. The
scan checked 224 positions, made 49 engine queries for cover and took
0.525 ms in this run. The sidewalk was its only match. Adding just
the right-side flag changed the tile from 0x0001 to 0x1001. No actor,
map name or tile was selected in the rule.

Neither unit moved. Both gained sight and the shot screen showed
4% hit, 0% crit and the full 50-point cover penalty. All six central
rays stayed blocked. The new line used the side opening. With the target on
the adjacent bumper tile (6,33,0) stock also denied a shot. The
same lean gave 16% / 16% with flanking listed in the details.

The hypothetical tile query from the street also changed from no
firing position to a right-side origin. The camera was too close
to check the normal overhead icon. Reverting the tile and refreshing
sight removed the shot again. The cached actor cover flags took
until tile re-entry to catch up in both directions.

The offline check found one such position among 209 eligible points in
the intact package and none among 949 in five other packages. The
live and offline sets of cover points differ. This is evidence for
reviewing the cover builder at narrow corners. A general tolerance
change still needs tests against thin walls, occupied step-outs and
terrain changes. The cover pass ran separately from the timed viewer
tests.

## Limits for a game change

* The test publishes when the game thread sees a quiet point. A job
  may finish against the previous snapshot before the correction.
  Use explicit terrain revisions and refresh affected observers before
  committing reveal and reaction events in a release.
* A changed mesh reference or fragment mask is observable. Arbitrary
  in-place edits to the same vertex buffer are a separate case. Neither
  the representation nor the actor filters cover every engine primitive.
  The two V6 sessions agreed with the game on 4,607 of
  4,608 sampled cross-layer ray answers. Eleven draws with uncertain
  bounds were skipped. A separate same-layer line on Snow disagreed
  on all six rays and remains unexplained.
* These are controlled battles, with one level per launch. Continuous
  map travel, save reload, heavy destruction, frame pacing and all
  fog and AI consumers still need verification.

The five snapshot sessions and the separate lean test all exited
normally and restored the recorded files.
No game or editor build is distributed with this note.
