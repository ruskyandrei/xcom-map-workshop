# EXP-257 · The missing Scout in turn-one fog

29 December 2026 · LWR 3.00.02 · F-1071

Farm Complete's crashed Scout was invisible in the shroud. Removing one
empty storey above the roof restored the outline on the low camera setting
and the detailed roof on the high setting. The squad stayed at the landing
and the surrounding ground remained unexplored.

## Which ships

The ten Crash and LandedUFO records in LWRExtended v7 use eight map
packages. Matched each installed map to its archive entry by SHA-256 and
read the active buildings with [buildings.survey](../../tools/bake/buildings.py).
Each had one active `IsUfo` building over the ship. The counts below are
the lengths of its actor lists in floor order, starting at ground level.

| Map | Landed | Crashed |
| --- | --- | --- |
| Farm Complete | — | 90, 8, **0** |
| Forest Railway | 85, 9 | 94, 8 |
| Red Cut Quarry | 56, 10 | 87, 9 |
| Snow Outpost | 248, 53 | 267, 49 |
| The Crossing | — | 95, 11 |

Five stock comparisons also had two floors with pieces on the last one.
These were the crashed Small Scouts on Farm and Badlands, the landed
Small Scout on River, the landed Large Scout on Creepy Forest and the
crashed Large Scout on Deep Woods. Earlier battle logs for all seven
other Extended variants recorded viewers over the roof. Some were earlier
builds. Of those seven, only Forest Railway Crash was played again here.

## How LWR chooses the height

In `RebalanceMutator.UFOFogLift`, LWR takes the first active UFO building.
For a ship with at least two floors, it takes the lowest bottom of the
**last** floor's volumes as the roof reference. At the default spacing
it samples columns three tiles apart inside the ship volume. It asks
the game for the floor below a point eight units under the volume top.
A floor at least as high as the reference minus 48 and below the volume
top qualifies. Viewers normally sit 96 units above those floors with
three tiles of sight. With no qualifying column, LWR puts viewers 48
units below the volume top with five tiles of sight.

Farm's last box runs from Z 497.647 to 1114.39 in the project.
The [writer](../../tools/bake/buildings.py) lowers cursor floor volumes
by 12 units. The roof reference becomes 485.647. The Scout roof mesh
itself is on the previous floor and spans Z 172.48 to 460.49. In play
none of the 49 samples qualified. The fallback put all viewers at
Z 1066, well above the hull. A campaign log and a fresh lab battle
both reported this fallback. Mesh bounds and stored tile heights alone
cannot predict the game's floor query after the startup rebuild.

The same extra box is in the v1 through v7 projects. Earlier packages
had a separate [UFO flag problem](EXP-246-ufo-commander.md). The 20
viewers in one earlier Farm log were over the farmhouse. Check the
logged XY bounds as well as the viewer count.

## Battle comparison

Used the [hidden lab](../../tools/skills/game-test/SKILL.md), the editor's
Small Scout crash setup and the first normal landing. These were fresh
test battles with saving off. On turn one, without moving or lifting fog,
looked at the ship centre from the starting floor and after scrolling
up to the highest camera floor. Both Farm views used XY (−5040, 912),
look-at heights 380 and 750, field of view 60, distance 3200 and pitch
−65. Forest Railway used XY (−1392, 240). Checked the six soldiers'
locations before and after, the `LWRUFOFOG` lines and the per-level
readback from `Mutate LWRTest UFOFog Depth`.

| Baked map | Viewers and world Z | Low view | High view |
| --- | --- | --- | --- |
| Farm v7, revision 28 | 49 at 1066 | Only fires stood out | No discernible hull |
| Forest Railway Crash v7 | 32 at 419–719 | Dim cutaway outline | Coloured metal and lights |
| Farm test copy | 32 at 355–528 | Hull rim around a dark interior | Blue-grey roof panels and lights |

On the original Farm, every in-volume fog sample up to Z 863 was zero.
Only at Z 927, 991 and 1055 did all 441 tiles per level read 255.
After the edit, 44, 108, 235, 288 and 288 tiles had nonzero fog values
at Z 223, 287, 351, 415 and 479 respectively. All three tests reported
zero tiles seen by the squad within the ship volume, six holograms hidden
and no new unit visible at the two-second check. The lab's configuration,
packages, saves and temporary files matched their pre-run inventories
after each exit.

## Map change

On a copy of revision 28, keep the UFO's two occupied floors exactly
as authored and remove its empty third floor. Keep the cursor floors,
footprint and ship flag. The built roof reference becomes Z 172 and
the building top becomes Z 509.828. Both retained floor lists matched
the original. The [stored tile data](../../tools/bake/tile_links.py),
including floor links and cover, and the startup rebuild order matched
as well. The mission records and spawn edits were unchanged.

This verifies a map edit for fresh missions. No existing tactical save
was tested. The published pack and editor project were left unchanged.
