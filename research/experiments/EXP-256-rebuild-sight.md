# EXP-256 · Native rebuild timing for cover, sight and fog

28 December 2026 · Windows EW, LWR 3.00.02 · F-1069

[EXP-255](EXP-255-runtime-sight-snapshot.md) found that a running game
can supply collision for the parallel sight workers. Its periodic scan
could miss the instant a viewer was queued. This follow-up asked if the
rebuild itself could drive publication, and tested what happened to both
unit sight and remembered terrain.

## Test

Used the [hidden battle procedure](../../tools/skills/game-test/SKILL.md)
with a private, build-specific diagnostic DLL. The normal game executable
and its instructions stayed unchanged. The initial scene came from the
loaded world. Enabling the experiment rechecked initial streaming and
roster changes once. Each later scene publication had to come from a real
terrain event. There were no periodic geometry scans or per-map collision files.
The test timer could receive commands. The first command after each blast
observed the result without moving a unit or requesting another refresh.

EW rebuilds dirty tiles in stages. An occupied tile can cause its unit to
check for changed cover in stage 3. At stage 6 the game checks old sight
before it queues viewers. The experiment observed the existing check in
that loop. At the first eligible unit the game thread captured updated
collision and supports. It kept immutable component trees for unchanged
objects. It also requested the native refresh path for every eligible
unit, even when the first old sight check failed. A previously hidden
cell can be part of a newly opened line. The refresh choice was confined
to the rebuild loop. Ordinary targeting calls kept their game answers.

## Destruction without movement

| Case | Event | First result |
|---|---|---|
| Commercial Alley, panel 309, (12,54,0) → (17,41,1) | 51 dirty tiles, one removed source, 522 retained | Both hidden → mutual sight and 20% hit / 20% crit |
| Snow Outpost, tree 2124, (26,21,0) → (26,35,2) | 63 dirty tiles, one removed source, 759 retained, two new support values | Both hidden → mutual sight and 13% hit / 13% crit |

Each case took one publication. Both directions at three physical heights
changed from blocked to clear. The copied geometry agreed. The native
observer words for the two units became 0xFF01. Returning to stock on
the same broken Alley map restored the hidden pair and no target despite
the clear physical traces. In the earlier curb comparison in that same
battle, the correction also retained the prior 26% / 0% → 76% / 50%
flank result without changing either cover value.

## Occupied cover on TruckstopPlus

Reused the air conditioner and van from EXP-255. A bounded one-tile
terrain request found the same narrow edge. During cover generation
the test granted just the right-side permission before the game
compared the new cover with the occupant's cache. Both the generated
mask and the soldier's cached mask became 0x1001 on the spot. Restoring
the ordinary rule in a second rebuild gave 0x0001. A third rebuild
gave 0x1001 again. The available shot followed those changes and
retained the full target cover penalty. Neither unit had to move.

Destroying the appliance left its collision flag on. The rebuild
detected two removed sources and one changed source in a 115-tile
batch. The original soldier lost cover in both the tile and the unit.
The shot remained available from the soldier's own tile. The Sectoid
went on overwatch. LWR explicitly exempted the short one-tile move.

The early stage-2 actor update briefly dropped the soldier's visible
enemy count from one to zero before the new jobs restored it.
A second trial on the same map held both early incremental actor
calls until the viewer queue finished. Even then, the soldier's count
was zero by stage 3 while the Sectoid's stayed one. The ordinary
viewer jobs restored both to one. Replaying a single update cost
3.760 ms and left the counts and cover fields unchanged. The 548 ms
hold spanned 35 game ticks. It includes about 451 ms before the
stage-6 callback and cannot be treated as CPU cost. A separate route
from the viewer merge can update actor sight independently of the
observed calls. The intervening writer has not been isolated. The Sectoid again went on
overwatch after the appliance broke. The three-tile order in this run
triggered a real 45% reaction shot. It missed and the move completed.

## Fog and reaction fire

Read the team fog update texture at the floor, eye and cell above, the
raw and checked viewer words, the native lists, the HUD and the firing
screen. In ordinary mode, 0 indicates unexplored, 160 explored and 255
currently revealed. A current high byte alone can light an obstruction
with no visible unit. An allocated chunk can also retain raw history
at cells the ordinary query considers invalid.

* On Snow the tree's removal changed both target cells from 0 to 255.
* At the stair from (57,68,2) to (61,68,5), the original game gave
  mutual 0xFF00 and no shot. The correction gave mutual 0xFF01 and a
  100% / 56% shot. Under the landing both units lost sight. A last-seen
  marker replaced the model even though the eye cell still had 255.
* At the original stair pair, ending the turn put the Sectoid on
  overwatch through the normal LWR sweep. Ordering a two-tile walk up
  the stair produced the warning. After confirmation the Sectoid fired
  an 83% reaction shot, missed and the soldier completed the move.
* With both soldiers out of range, the same alien's floor and eye became
  160. The terrain went gray and retained a marker. Returning to the
  stair restored the current eye and sight in both directions.

The first shelter test exposed a missing secondary mark. The eye
was current, but the supporting cell was still explored. A separate
test propagated newly gained origins to the immediate vertical
neighbors only where both sides of the boundary were open, with
firing bits only on floors. At unchanged positions after destruction,
turning this off and on changed floor / eye / above from
255 / 255 / 255 to 160 / 255 / 160 and back. Both actor eye words
stayed 0xFF01. Closing a ray can
require removing only one of several contributions to a visibility
word. That remains a reason to implement this at the native ray writer.

The small LWR enemy tracker could keep showing a hidden label even
while the actual shot was available. This differed from both the
firing screen and the native actor lists.

## Measurement

| Battle | Capture on load | Capture on first change | Median extra per viewer | p95 extra |
|---|---:|---:|---:|---:|
| Commercial Alley | 14.408 | 1.182 | 0.136 | 0.579 |
| Snow Outpost | 9.570 | 2.081 | 0.170 | 0.786 |
| TruckstopPlus 9 | 5.772 | 0.794 | — | — |
| Alley 10 | 13.774 | 1.022 | 0.122 | 0.537 |
| TruckstopPlus 11 | 5.826 | 0.820 | — | — |

All times are ms. Capture includes gathering, updating and publishing.
It excludes the rest of the terrain rebuild, subsequent viewer jobs and
rendering. Each timed battle used three registered viewer slots, six
warm-up blocks, 48 measured triples per slot and rotated orders of
original, pass-through and corrected workers. The same world observer
was attached across the three modes. Sampled pass-through signatures
matched the original. Timings include queueing, scheduling and merge.
The first two battles gave 288 matched triples. The median within-triple
extra time was 0.159 ms and p95 was 0.714 ms. These measurements do not
predict frame rate or a whole turn.

Across all three timing sessions the median extra per viewer was
0.132 ms and p95 was 0.684 ms in 432 matched comparisons. The
TruckstopPlus rows report the first bounded rebuild of the occupied
sidewalk. No viewer benchmark was run in those sessions.

## Limits

* The callback removed recurring unchanged scene scans. Capturing on
  every batch still has a cost, as does requeueing all eligible viewers.
  Bursts of destruction and large squads need frame and turn profiles.
* Both destructive comparisons recorded an earlier actor visibility call
  during stage 2. No unfinished solver job was observed at those two
  publications. The test protects the snapshot during use but does not
  ensure a whole job, actor notification and fog update always share
  the same revision. A native implementation needs to reject obsolete
  work before side effects and include changes outside the dirty loop.
* This covers controlled test units. Unopened pods, campaign travel,
  save restoration, closure of every previously clear line and the full
  renderer are separate tests. No editor change is needed to use this
  finding.

One initial diagnostic rejected its own attached observer. It exited
normally and restored the lab. The guard was corrected and regression
tested before repeating the trial. All successful runs used a fresh hidden battle.
The recorded executable, temporary helpers, lab configuration, saves
and staged content were checked after exit.
