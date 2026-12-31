# EXP-268 · River boulder cover on Snow Outpost

31 December 2026 · Enemy Within with LWR 3.00.02 · F-1082 · KB-233

## Which stop

The bend, the pine and small rocks on one bank, the fallen trunk on the
other and the boulder by the next bend point to a soldier at
(48, 16, 0), facing the river rock at (48, 17, 0). These are zero-based
build tiles. The battle that prompted the check was unavailable.

Check the 30 December full builds of Snow_outpost revision 22 and
Snow_outpost_crash revision 23. The map packages matched the installed
copies and both the regular and Slim LWRExtended v8 archives by SHA-256.
Use a fresh battle for each in the marked LWR 3 lab. Take a tactical
save on turn one, before moving anyone.

## What the map and the battle store

Each map has six large river rocks. Each pairs a rotated `RocksNoWalk96B`
with a high 96 × 96 cover block, set to break together. Smaller stones in
the water are decoration. The [tactical grid](../../tools/shapes/tactical_grid.py)
allows a stop at every straight neighbour of the six blocks. The built
cover flags and [directional sweep](../../tools/bake/tile_rule.py) agree
on all 24 high faces per map. The saved cover words also give full cover
on those faces in each fresh battle. Read the flags store immediately
after the [static store](../../tools/lab/save_tiles.py) in the save.
The archived map packages from v3 through v8 agree on these faces.
Only the current builds were played.

At (48, 16, 0) the floor point is (4751, −1969, 3) and the cover point
is (4751, −1961, 3). The cover word 0x1101 gives high cover toward +Y
with both leans. The cover and pathing sweeps meet the block at 48 units.
The engine sweep first meets the visible rock at 30. Compare the sweeps
with [cover why](../../tools/mapmaking/cover_checks.py) using
`mapmaker cover why <key> 48 16 0 --hits --json` on the matching build.

## What the soldier receives

Place a soldier at (48, 15, 0), reselect and order a regular one-tile move
to (48, 16, 0). Read the selected unit before changing selection. The
landed soldier stopped at (4750.80, −1961.06, 129.16) and the crash
soldier at (4751.00, −1961.15, 129.14). Both reported `m_bInCover` false,
`m_iCurrentCoverValue` 0 and `CurrentCoverPointFlags` 0. The soldiers
stood against the rock without the high shield. Compare the unit's Z
with its approach height of about 70 on the same flat ground.

After switching soldiers in the crash battle, the first soldier stood
at (4751.06, −1969.06, 70.19), back at the tile centre. The cover value
and flags remained zero. A later position check alone would miss the
rise at the end of the move. Compare [EXP-241](EXP-241-slope-cover-and-canopy.md)
for a similar discrepancy on a slope.

## Same side of each rock

Each soldier in the crash battle walked one ordinary step to the tile
on the −Y side. Each tile stored 0x1101. The table gives the selected
unit's cover value on arrival, separate from any extra defence on the
unit flag. All tiles are on level zero.

| Rock | Last step from | Soldier tile | Unit Z | Cover |
| --- | --- | --- | ---: | ---: |
| (3, 19) | (4, 18) | (3, 18) | 70.19 | 50 |
| (15, 17) | (15, 15) | (15, 16) | 70.16 | 50 |
| (29, 19) | (29, 17) | (29, 18) | 70.19 | 50 |
| (48, 17) | (48, 15) | (48, 16) | 129.14 | 0 |
| (60, 21) | (60, 19) | (60, 20) | 70.16 | 50 |
| (72, 18) | (72, 16) | (72, 17) | 70.19 | 50 |

The soldiers with 50 cover had a full shield and flags 0x1101. The
landed battle tested only the reported stop by walking. The other
three faces of each rock were checked only in the package and saves.

## Collision to investigate

The visual rock still blocks actors even though its walking, cover and
sight roles are off. Its collision reaches past the block and has a
shoulder at Z 61.99, about 59 above the riverbed. This is a possible
explanation for the rise. Early contact alone is a poor predictor.
At (72, 17, 0) the engine sweep hits the rock even sooner, at 19 units,
and the soldier stays on the riverbed with full cover. The soldier
stops at Y −1870.46, short of the cover point at −1865.

A controlled check would leave the block and floor fixed, fit the
visible rock's collision inside the block and repeat the moves.
No map was edited for this check.
