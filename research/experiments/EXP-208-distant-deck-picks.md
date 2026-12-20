# EXP-208 · A distant pick on a deck

20 December 2026 · LWR 3.00.01 (`--game lab3`) · one hidden run · [F-993 and F-994](../findings-register.md)

[EXP-207](EXP-207-the-trial-map-in-the-game.md) picked the ground twice on a small deck from six columns away,
then picked the two storeys correctly from nearby. Was the failure in the map or the way the test aimed?

## Holding the map and soldier still

The two files of EXP-207's trial map remained staged. Checked both SHA-256 hashes against the same build, added
the same two README lines to the lab copy and used the same hidden start, squad and first turn. The soldier
stood at (7, 22), about (-1393, 815), facing the task of picking (13, 20) at (-817, 623). The model there has a
192-square plate at z 168 to 184 and its own legs. The ground is at 0. The cursor reads 64 above the picked floor.

The hidden desktop's mouse is at the top left of the screen. Even when the camera looks straight down, the ray to
that corner runs sideways. The game's [mouse pick](../native/mouse-cursor.md) uses the hit on that ray before
snapping it to a tile. At each pick the test read `XComHUD CachedHitLocation` and `XCom3DCursor Location`,
`m_iRequestedFloor` and `m_fBuildingCutdownHeight` with `getall` while the aiming camera was still in place.

## Results

All rows snapped to (-817, 623). Heights and cutdowns are rounded to whole units.

| Camera | Storey | HUD hit (x, y, z) | Cursor z | Cutdown |
| --- | --- | --- | --- | --- |
| Original | 0 | -788, 587, 1 | 64 | 166 |
| Original | 1 | -814, 654, 1 | 64 | 384 |
| Manually raised | 1 | -822, 601, 185 | 248 | 384 |
| Raised with whole-tile corrections | 1 | -863, 668, 1 | 64 | 384 |
| Raised with whole-tile corrections | 0 | -789, 588, 1 | 64 | 192 |
| Raised and centred by the HUD hit | 0 | -811, 621, 1 | 64 | 192 |
| Raised and centred by the HUD hit | 1 | -817, 626, 185 | 248 | 384 |
| Raised and centred by the HUD hit, back down | 0 | -811, 621, 1 | 64 | 166 |

- **Reproduced.** In `distant-before` the upper left corner sees ground. At a camera distance of 1,256 a ray
  reaching 576 units along x shifts about 84 units along x in 184 of height, more than half a tile.
- **Camera control.** `SetOverheadCameraParameters 12.04 5024 -89 | SetCameraYaw 261.44` put planks at the corner
  in `steep-probe` and the pick on top. Raising the camera alone still let a whole-tile correction put the hit
  within three units of both edges of the tile (`distant-after`, the intermediate attempt).
- **Passed with the corrected helper.** `aim` now pulls back while narrowing the lens and corrects by the actual
  hit. `distant-centred` shows planks at the corner and the cursor reads 248. On floor 0 the cursor reads 64
  under those planks (`distant-ground`). The deck and its collision were unchanged.

## Limits and cleanup

The two ground hits of the final helper were identical to the logged precision. Their cutdowns differed. A
single scroll down also left requested floor 1 until `aim` set floor 0 explicitly. The reason for the differing
cutdowns remains open. Check the cursor z and the actual hit when judging a floor. A long walk, other maps and
the farthest reachable picks were outside this run.

Ended with `send <out> quit`. No game or temporary DLL of the test remained. Both INI hashes matched the
backups. The two staged packages and the map pack remained in place. Pictures and logs stay in the lab.
