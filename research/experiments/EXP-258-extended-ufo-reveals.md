# EXP-258 · Where the UFO shows through turn-one fog

29 December 2026 · LWR 3.00.02 · F-1071

## Farm Complete rebuild

Applied the [two-floor edit](EXP-257-ufo-fog.md) to Farm Complete
revision 28. The diff changed one building. It kept the two occupied
floors, the cursor floor setting, the UFO flag and the project picture.
The full editor build of revision 29 used the pack's compact compression
and 256-pixel paint pages. The map and its dropship intro both matched
the tested revision 29 packages byte for byte. There were no compiler
errors or omitted edits. The existing compiler warnings were unchanged.
The released v7 archive still has revision 28.

## Turn-one checks

Ran the six variants left after [EXP-257](EXP-257-ufo-fog.md) in separate
[lab battles](../../tools/skills/game-test/SKILL.md). Matched each map
package to v7 by SHA-256. Used the standalone build's intro and the
first matching mission record and normal landing. Checked the loaded
map, mission type and ship. With fog on, looked at the ship from the
starting camera floor and again on the highest floor. The squad stayed
at the landing for both pictures. The two Farm cases and Forest Railway
Crash below are the earlier controls.

| Map | Mission | Camera floors | Viewers | Viewer Z | Starting view |
| --- | --- | --- | ---: | --- | --- |
| Farm v7 | Crash | 0 → 6 | 49 | 1066 | Fires only, no hull even on 6 |
| Farm rebuilt | Crash | 0 → 6 | 32 | 355–528 | Faint rim |
| The Crossing | Crash | 0 → 4 | 32 | 484–656 | Almost black |
| Forest Railway | Landed | 0 → 3 | 32 | 419–719 | Dim outline under smoke |
| Forest Railway | Crash | 0 → 3 | 32 | 419–719 | Cutaway silhouette |
| Red Cut Quarry | Landed | 3 → 5 | 32 | 612–784 | Roof already visible |
| Red Cut Quarry | Crash | 3 → 5 | 32 | 612–784 | Roof and opening visible |
| Snow Outpost | Landed | 0 → 3 | 78 | 471–984 | Dim edges and highlights |
| Snow Outpost | Crash | 0 → 3 | 80 | 471–984 | Dark outline with a bright spot |

The roof was visible at the upper setting on all eight maps with the
rebuilt Farm substituted for v7 Farm. In all six new battles, the
`LWRUFOFOG` two-second check reported no new visible units and
`Mutate LWRTest UFOFog Depth` counted zero tiles seen by the squad
in the ship volume. The before and after positions of the six soldiers
matched in each run. After each exit the lab configuration, staged
packages, map packs, temporary files and saves matched the pre-run
inventory.

The Crossing is the clearest example of why the initial view alone is
inconclusive. At ground level the centre of the picture was nearly black.
Raising the camera showed the Scout's panels and lights. The landed
Quarry started higher and already showed its roof. The two ships had
the same viewer count.

These are fresh battles with one landing per map. The extra Fighter
and Raider rotation records on the landed Railway and Outpost maps
share the same map files and were not launched separately. The Quarry
checks cover the v7 builds. The subsequent project edits changed a
sight flag on a distant Dispatch panel, leaving the ships untouched.
