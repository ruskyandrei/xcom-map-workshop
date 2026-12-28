# EXP-251 · A street flank and a stair seen from both sides

28 December 2026 · EW with LWR 3.00.02 · F-1064

## What the game reads

In the [native sight calculation](../native/line-of-sight.md), each viewer
has a map with a low bit for each available firing position. A location
can have scenery visible in fog without a firing position seeing an
enemy there. The grid ray checks both sides of a crossing. Reversing a
ray can change the order in which it crosses edges.

In this LWR build a soldier can see a target and pass the angle test
while failing to flank it. The ordinary flank check can ask whether
the *target* sees the proposed firing position. A one-way obstruction
can therefore leave the cover penalty on an available shot.

Checked this with the [hidden game procedure](../../tools/skills/game-test/SKILL.md).
Each matched pair used the original game executable, the same actors
and the same geometry. Temporary lab packages held the relevant native
data steady at mission start. Only sight bits differed within each pair.
Compared both units' enemy lists, the LWR visibility diagnostic, explicit
world traces and the Standard Shot screen with fog on. The static shots
below are offers, before firing. Coordinates are floor tiles.

## Commercial Alley EWI

The road at −16 and sidewalk at 0 straddle a vertical cell boundary at
−1. Their sampled eyes sit at 31 and 95. The 16-unit surface difference
becomes a 64-unit difference for a sight ray. The ordinary streamed patch
levels the street with hidden floors. Both natural-road trials left out
the same 36 hidden pieces and six associated startup rebuild volumes.

| Road at (5,51) looking at (6,43,1) | Soldier sees target | Target sees soldier | Hit / crit |
|---|---|---|---|
| Leveled, floor 1 | Yes | Yes | 76% / 50% |
| Natural, floor 0 | Yes | No | 26% / 0% |
| Natural, two sight edges open | Yes | Yes | 76% / 50% |

The target kept full south cover, flag 2. On the natural road both
explicit world traces cleared. The reverse tile ray ran into the
planter. The test cleared DOWN on (6,48,2) and +X on (5,48,1). The
soldier's own sight and the angle test stayed true. The reverse map
test and flank changed together in both the current and hypothetical
position checks. The details changed from full cover costing 50 hit
to flanking giving 50 crit. A second, centered placement reproduced
the original failure.

An independent flag on the same test map checked the opposite mistake.
Looking from (16,9,1) to (18,11,6) through roof trim, the game offered
100% hit and 51% crit. The reverse check blocked. Both world traces hit
trim. Setting UP at (17,10,5) closed the shot and left both lists clear.

## Snow Outpost

Used the original v5 flight in [EXP-181](EXP-181-ramp-sight.md). The
matched control and test omitted the same 103 overlapping startup rebuild
volume references. The ordinary v5 map and control agreed on all six
placements. The test cleared +X at (57,68,3), +X and DOWN at (58,68,4)
and DOWN at (59,68,5). No supporting blocks were added.

A = (57,68,2), B = (58,68,3), C = (61,68,5). Sight is soldier to
Sectoid / Sectoid to soldier. The soldier is at the first position.

| Pair | Control | Test | Test hit / crit |
|---|---|---|---|
| A to C | No / No | Yes / Yes | 100% / 56% |
| C to A | No / No | Yes / Yes | 100% / 63% |
| B to A | No / Yes | Yes / Yes | 100% / 77% |
| A to B | Yes / No | Yes / Yes | 100% / 77% |
| (56,68,2) to (60,68,5) | Yes / Yes | Yes / Yes | 100% / 55% |
| C to (62,68,2), under the landing | No / No | No / No | No target |

Setting `bUseLineChecksForFOW` true on the running control's world
data and moving both units left A to C blocked both ways. The runtime
setting was read back and restored. Both independent traces cleared.
The diagnostic's line column can still consult the viewer map in range.

A real one-tile ascent from A to B worked in both ordinary v5 and the test.
With the Sectoid at (60,68,5), ordinary v5 stayed one-way. The test kept
both units visible to one another at both ends. In the separate end-turn
check the alien turn log recorded the Sectoid seeing a soldier and being
seen. The Sectoid stood still and went on overwatch at turn end.

In a separate run with the soldier at A and Sectoid at C, the alien
turn also reported mutual sight. The Sectoid entered ordinary overwatch.
An uphill move order across two tiles produced a warning for one predicted
reaction shot. The driver left the repeat confirmation pending. The
soldier stayed in place, so actual reaction fire remains unverified.

## Limits

Treat the local face edits as experimental inputs only. The replay checked
all directed stop pairs in reach in a square extending six tiles each way
from each test area. The street changes opened 44 of 26,406 directions
and the stairs 15 of 35,910. All 59 cleared at 80, 96 and 112 units above
the two floors in the direction tested. The roof flag blocked 87 of 55,932.
Eight of the 87 cleared at all three heights, including both directions
between (14,5,1) and (18,12,6). That side effect is an offline prediction.

These checks locate the cause and show how a changed sight input reaches
both sides of a battle. They do not establish a general fix, validate
explored fog or measure the cost of a different solver inside the game.
The lab files were restored. No shipped level or tool changed.
