# EXP-236 · Release checks in a live LWR battle

22 December 2026. Follow-up to [EXP-235](EXP-235-release-fix-checks.md). Use the
[hidden lab procedure](../../tools/skills/game-test/SKILL.md), the marked LWR 3 copy and
the standard six-soldier test squad. Run one map at a time. Check the loaded map in the
game log and retain the game's pictures and test saves privately. Close the game normally
and verify the original environment before switching builds.

## Starter deployment

Start a fresh mission on the 45 × 54 flat starter with the original grass. The squad
landed. Order an ordinary move from (240, −336) onto the previously isolated (−145, −145)
and another off it to (−145, 47). The active soldier arrived at both destinations at
about Z 67. Grow the 26 × 34 starter to 37 × 41 and repeat from the relocated landing.
The same soldier reached (−529, −145) from (−624, −336), then (−529, 47).
Use the soldier's location after each order as the evidence. The movement count alone
does not identify the path. The resized run's second move also triggered a pod reveal.
The corrected Quick build repeated the first pair of moves to the same coordinates.
This confirms the tested deployments and stops. It does not establish that every
isolated stop in an older build could prevent deployment.

## Original grass

At a constant camera yaw of 295, field of view 50, distance 1,256 and pitch −80, compare
the [same lightmap joins](EXP-235-release-fix-checks.md) on Quick and full builds.
Use (480, 384) for the four-plane junction. Check (480, 64), (480, −930) and (290, 384)
as well. Inspect beside the partial planes on an 18 × 19 crop. A cyan movement-range
overlay can cross the grass. The cut edge of the play grid itself was not visible.
No long dark line appeared in the open grass. The original Quick test did expose
dark rectangles near the landing, separate from these joins.

### Retained Quick lighting

The top change shifts old lighting relative to the grass. A few original rectangles
still held shadows of scenery absent even from an empty New map. The Quick fix checks
all texels read by the inset top on both textures. For a dark footprint, prefer a clean
rectangle with the same atlas pair, coordinate scale, matching top medians and the
closest light on the sides and bottom. Leave a reader alone when there is no safe match.
Six of 30 placements on 45 × 54 changed bias. All 30 tops read back clear, and the
world data, slot indices and scales matched the earlier Quick build.

Repeat the deployment with the corrected Quick build. The two rectangles above
the squad disappeared. In the 1,280 × 720 deployment images count pixels with
all RGB components below 16. In the half-open screen boxes from (330, 12) to
(435, 40) and (664, 115) to (818, 183), the counts fell from 1,816 and 5,845
to zero in each. This does not identify the separate raised-patch report in
[EXP-224](EXP-224-painted-surfaces.md), which used a full bake.

### Fresh shadows

Put the Bar dumpster at (528, 336, 2). Check the footprint from above, then use
field of view 34, distance 1,256 and pitch −45 looking at (510, 365, 5).
With the prop faded out, the first full bake showed a sharp right angle in the shadow.
Each plane had filled hidden ground from its own neighbours. Tracing through the inside
of the dumpster made the step worse. The corrected bake shares real samples at adjacent
top edges and fills the buried area from both sides, retaining the ordinary fill outside
their reach. Matching exact actor positions missed 24 of 49 neighbours due to tiny
differences in the original coordinates. The existing starter block check found all 49.

Sample the two raw lightmaps as in EXP-235. At (480, 320) the two sides of the shadow
read 213.72 / 180.33 and 234.39 / 174.06 before the fix. They now read 180.33 / 180.33
and 173.88 / 174.57. At the exact four-way corner the second channel spans 168.00–171.68
after compression, down from 165.87–192.67. On open ground without the dumpster the
same corner reads 217 and 255 on all four planes. The complete world data of the two
caster packages matched. All 2,427 destinations remained reachable.

In the matched overhead and oblique views, the corrected shadow stayed by the
dumpster with no sharp quadrant edge. Against the first caster build, all 8,062
pixels differing by more than 16 in any RGB channel in the overhead view were
inside the screen rectangle (465, 331)–(636, 485). No second shadow appeared on
the exposed grass in the other sampled views. The distant southern view included
a landing marker and soldiers, so it was checked visually.

The matching Quick control showed the faded prop and continuous grass without a
new static shadow. Repeat the same junction view on full builds with the starter
palette assigned, first without a stroke and then with a 240 × 240 earth stroke
centred at the junction. The first view showed the different grass finish and
the second a continuous patch of earth. Neither showed a straight dark join.
These observations apply to the tested LWR layout. The plain EW path is unchanged.

## Wildfire

Use the three variants from [EXP-235](EXP-235-release-fix-checks.md) with the ordinary
test squad, saving enabled and no aliens. Keep the map pack that competes for the same
test slot out of the staged runs. Use the original game map for the control. The
control's source digest matches the exported base. In the combined variant, place
a soldier near each foot for setup, then issue ordinary movement orders. Query
`XGAction_ClimbLadder.m_kLadder` and `m_bAscending` during each move. Verify both the
ladder identity and direction. A destination and the logged distance alone can also
describe a drop or a jump.

| Ladder | Foot tile | Top tile | Observed descent |
| --- | --- | --- | --- |
| 10 | (32, 47, 0) | (32, 48, 7) | ClimbLadder 1, descending |
| 11 | (44, 47, 0) | (44, 48, 7) | ClimbLadder 3, descending |
| 25 | (38, 74, 0) | (38, 75, 3) | ClimbLadder 5, descending after reload |

The corresponding ascent actions were 0, 2 and 6. The short uphill move finished
too quickly for the first action query. Slowing the simulation for that one order
captured action 6 and confirmed its ladder reference. The active soldier reached
each foot and each roof. The combined package lacks a stored descent on
11 before rebuilding. The live route and the named action show that the rebuilt
battle supplied it. The short ladder also has parallel jump and wall-climb links
on the way up. On the way down, the cursor could stay on storey 1 when asked to
switch to 0. Aiming at the foot without forcing a storey selected the correct spot,
confirmed at world (−145, 3023, 64) before clicking.

For each tactical quicksave, use [save_tiles](../../tools/lab/save_tiles.py) with
`--links X Y Z` at both endpoints. Compare the destination, traversal pair, end
points and matching object reference within that save. The reference is local to
the save. Repeat on all live original ladders. In the combined run the deployment
save, the turn-three save at the top of 25 and the save written after loading it
each contained 15,370 floor records. All 19 ladders offered a climb up. Fifteen
offered one down. The exceptions were 5, 23, 26 and 27. Each offered a drop there,
and neither endpoint appeared in the combined package's own rebuild order.

Load the original map directly without staging and save on turn one. Repeat with
the separate sight-only and blocks-only test builds. The original and sight-only
saves had 15,292 floor records each, the blocks-only save 15,370. All three
showed the same 19 climbs up, the same 15 climbs down and the same four drops
as the combined build. **No original descent was lost in these battles.** A
prediction made solely from the package cannot identify every runtime drop.
The three named ladders were walked in the combined battle. The other comparisons
measure available routes in the saves. A queue containing only the top still has
no proven ordering repair.

## A wall and invisible high cover

On a disposable Bar variant, use the [helper trial](EXP-235-release-fix-checks.md).
Place an invincible high block at each of (23, 8, 0) and (12, 8, 0).
Give each a separate invisible, one-health parent linked only to its own block.
Register that parent in six adjacent wall columns. Keep a separate central wall
without either helper. Observe the tiles from the north at Y 9. The lab package
and the first save both had two occupied tiles without standing floors. The
south-facing cover flags on both neighbouring tiles were 0x2202, and a soldier
on each read 50 cover. A standard shot at a target three tiles away hit for six
damage. Both block tiles and both cover reads in the next save were unchanged.
This shot was beside the wall and hit a unit. It cannot rule out every damage path.

The first attempt on the distant wall stopped during camera setup. Discard the save
labelled for that test as damage evidence. The pre-blast read showed health 3 on both
blocks and 1 on both helpers. With the cursor on the east wall at (−529, −1201), issue
`ExplodeIt 150 1 1000`. The world work queue restarted at 41 and then 46 tiles.
The game reported a fatal error and exited with 0xC0000005 before the next read or
save. The test harness restored the slot, map pack, configuration and saves.
The timing alone cannot identify the faulting object or distinguish blast damage
from column damage. No east removal, surviving west control, fire behaviour or
post-break reload was established on that run. **Reject this helper for release.**
The compiler warning and the prop workaround remain. No ordinary Workshop build
contains the experimental helper.

For the distant damage control start a separate battle on the same package. Save,
then use the same blast at the central wall (−1009, −1201). All six of its chunks
had negative health. The delayed view showed rubble between the intact walls.
Both helpers retained health 1 and neither had a recorded damage class. Both saves
had occupied tiles 0x429F7C and neighbouring cover 0x2202 at both checks. The
driver quit normally and verified restoration. This passes the distant control
only. It does not explain the local crash.
