# EXP-104: the camera over a grown grid's new area, before and after its camera blocking volumes go

Date: 28 November 2026. Status: **played: passed** ([F-252](../findings-register.md) verified). Played unattended in
the LWR v3 lab copy (LW Rebalance 3.00.00 beta 19) by the game-test skill, named with `--game lab3`.

## The question

A report on Act1_IntroLevel grown from 19 to 35 tiles deep: the battle's camera often turned to look straight down,
as if inside a wall. F-252 read the cause offline: the map's camera blocking volumes stand just outside its grid, the
game's camera turns down while it stands inside one, and the grown grid's new strip (y 576 to 2112) lies where two of
them stand. The fix (`shell.camera_volumes_out`) takes those out as the grid grows. Does the camera turn straight down
over the new strip before the fix, and not after it?

## The map

`CameraGrownIntro`: Act1_IntroLevel grown to 62 by 35 tiles with the map's ground laid over the new strip, and one
landing zone at (286, 1007), inside the volume at x -2541 to 547, y 819 to 2547. Built quick twice, by the code before
the fix and by the fixed code (whose shell stage took out `GameCameraBlockingVolume_0` and `_9` and kept the two to
the south), each staged by Play in game and played as the map's mission.

The readback: `getall XGCameraView iObstacleObstructionPitch`, the pitch the camera's obstacle rule eases to, in
Unreal rotation units (-16384 straight down, about -8192 the usual 45 degrees), on the plain, scroll and cursor
views; a shot each time.

## Runs

1. **Before the fix.** As the battle started, with the camera on the squad at the landing zone: -17203 on each view,
   past straight down; the shot looked straight down on the soldiers' heads with the buildings around them splayed
   out. With the camera on a soldier put in the map's own area (-1970, 47): -10241 easing to -8193, the usual angled
   view. Back on a soldier in the new strip (94, 1199): -18432, straight down again.
2. **After the fix.** The squad landed in the new strip; as the battle started: -6963, the usual angled view of the
   squad beside a building's corner. In the map's own area: -8191; in the new strip at (94, 1199): -8191, the usual
   angled view.

Moving the camera by `aim` shows nothing here: it keeps its own straight-down aiming camera. The camera was brought
onto a soldier instead (Tab, after `SetOverheadCameraParameters 70 1256 -45`).

## What it settles

F-252's cause and its fix: over a grown grid's new area the camera turned straight down inside the map's camera
blocking volumes, and with the volumes the new area reaches into taken out it keeps the usual angle there, as in the
map's own area.
