# EXP-157 · The black screen after the Quarry dropship intro

14 December 2026 · [F-400](../findings-register.md) · [KB-91](../../KNOWN-BUGS.md)

## What the player waits for

Three direct Long War Rebalance launches of Red Cut Quarry Crash with saving off reached
player control about ten seconds after the dropship intro. These are existing game and
Workshop logs. The last launch followed a Quick Build. Times below are seconds.

| Run | Peak tiles before intro end | Intro end | HUD ready, estimated | Input back | Intro to HUD | Intro to input |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| A | 80,641 | 15.12 | 23.75 | 25.29 | 8.63 | 10.17 |
| B | 80,645 | 17.02 | 25.45 | 26.98 | 8.43 | 9.96 |
| C | 80,645 | 14.57 | 22.92 | 24.45 | 8.35 | 9.88 |

Use the largest `WorldData: Restarting work queue` count before `m_bTacticalIntroDone`.
For HUD readiness subtract the time since the HUD came up in `LWRLOADHOLD input back`
from that line's timestamp. In the installed scripts, `RebalanceMutator.LoadHoldTick`
checks for an initialized HUD and no movie, then holds input another 1.5 seconds. This
estimates the game's readiness check. The logs do not time the first visible frame.

In 16 other direct launches on five Workshop maps, queues ranged from 16,229 to 45,662
tiles and the same interval to HUD readiness was 1.66 to 3.25 seconds. An early landed
Quarry layout took 2.38 seconds with 33,568 tiles. A later landed test took 10.49 seconds
with 80,652 tiles. Layout and frame rate were not controlled in these comparisons.

## Why the screen is black

Read `XGBattle` and `RebalanceMutator` from copies of the installed packages with
[UeDecompile](../../tools/upk/UeDecompile.cs). The battle starts rebuilding during the
flight. At intro end, `LevelCinematicIntro` fades the camera to black. If tiles remain,
it raises the rate to 1,000, yields each frame while `IsRebuildingTiles()` is true and
restores the usual rate of 16. Only then does it restore the pawns and enter play.
The [native rebuild](../native/ladder-links.md#the-rebuilds-work-set-and-a-ladder-copys-order-8-november-2026-step-g5)
makes several passes over one set of tiles.

In C the queue grew from 102 to 80,645 at 8.46. At 16.44 the first `LWRDOORVIS`
report hit its 15-second limit. The next report included `set off again, tile rebuild`.
`DoorVisTick` adds that tile reason when the native rebuild is still active. Its timer
can also wait for visibility and battle state. It cannot measure the black screen.
The HUD tracker appeared in the log at 22.68 and the input hold began at 22.87.
The rebuild is the strongest explanation for the long wait. The log has no timestamp
for the final tile, so the exact share of that interval spent rebuilding is unknown.

## Why this map queues so much

The grid is 86 × 80 × 18. In C the first twelve volumes each cover a ladder top.
The [resize volume](../../tools/bake/shell.py) comes next. Its radius of 6,820 units
reaches the whole grid. The [build](../../tools/bake/native_copy.py) also puts a
volume over the cleared grid and marks tiles near changed pieces for rechecking.
The resized shell alone queues 11,878 tiles. After placing the pieces and writing
[initial tiles](../../tools/bake/start_tiles.py), all 80,645 tiles with a low static
flag bit set fall within reach. Overlaps queue each tile once.

Count the unique keys of `native_copy.rebuild_order` on the main package. Read the
[floor store](../../tools/upk/world_links.py) and match its actor references to the
build's ground plates with only a top face. In each column count queued tiles below
the highest such plate record. Every tile counted there was occupied, with its floor
flag clear and no movement links. At (82, 38), levels 0 through 9 sit under the
walkable surface at level 10.

| Package | Queued offline | Below a plate | With movement links in the queue |
| --- | ---: | ---: | ---: |
| Crash, C | 80,645 | 42,065 | 6,443 |
| Crash, later full build | 80,644 | 42,065 | 6,439 |
| Landed, later full build | 80,643 | 42,077 | 6,446 |

The two full builds were read offline. The buried cells account for 52% of the
queue by count. Their cost per tile and which can safely keep their stored data
are unmeasured. A useful controlled test would keep the terrain and intro fixed,
reduce rebuild coverage inside solid ground, then compare startup time, movement,
cover, sight and ladder links in fresh battles and after reload.
