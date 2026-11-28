### A grown grid takes out the camera blocking volumes it reaches into (KB-37 fixed)

Over a grown grid's new area the battle's camera no longer turns to look straight down (KNOWN-BUGS.md KB-37, taken
out; findings register F-252). Many maps place invisible camera blocking volumes just outside their play area, and the
game's camera turns down step by step, to straight down, while it stands inside one; the Build grew the grid into
them and left them. Reported on Act1_IntroLevel grown from 19 to 35 tiles deep, whose landing zone stood in one.

- [shell.py](../../tools/bake/shell.py) `camera_volumes_out`, in the grid's growth: each `GameCameraBlockingVolume` in
  the level's actor list that stands outside the map's own grid and reaches into the grown one is taken out of it; one
  that reaches into the map's own grid is the map's design and stays, as does one that can't be read. The report's
  `resized.cameraVolumesOut` names them, and the build's manifest too (`shell.grid.cameraVolumesOut`,
  [build.py](../../tools/editor/build.py)).
- [native_copy.py](../../tools/bake/native_copy.py) `hull_box`: a volume's world box from its brush component's saved
  convex hull (BrushAggGeom's ElemBoxes), for the cooked volumes that save no brush model (every camera blocking volume
  read).
- Only the camera reads these volumes (the class ignores every other collision), and a cleared map has taken all of
  them out since the Clear map plan; nothing else in the battle changes.
- The guide's Map grid section says the camera is free over the new area; its Grey boxes item says a copied van has
  boxes of its own (the change before this one).

Checked: `bake` (test_shell.py: Act1_IntroLevel grown takes out `GameCameraBlockingVolume_0` and `_9` and keeps the
two to the south; the hull read to the unit), the full bake, editor, viewer and node suites; played in
[EXP-104](../../research/experiments/EXP-104-grown-grid-camera.md) on the LWR v3 lab copy: built before the fix the
camera looked straight down over the new strip (pitch -17203 to -18432) and at the usual angle in the map's own area,
built with it the usual angle in both (about -8192).
