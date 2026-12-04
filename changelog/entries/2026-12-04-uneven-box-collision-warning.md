### The Build warns of a piece sized unevenly whose collision the game cannot size

In the size tool plan's Z0 game run ([EXP-117](../../research/experiments/EXP-117-sized-pieces.md), F-319), a FogPod
sized 2 by 1 by 0.5 collided with nothing: a soldier stood inside it, it gave no cover, and a shot passed through. This
held on the original and on a copy. Its simple collision is a box, and the game's log said it "cannot 3D-scale
rigid-body primitives (sphere, box, sphyl)". The same pod sized evenly or mirrored collided. A dumpster, whose
collision is convex hulls, was cooked anew at every size and collided at all of them.

- [collision.py](../../tools/viewer/collision.py) `shape_counts` reads how many spheres, boxes, capsules and convex
  hulls a mesh's simple collision has; `UNSIZABLE` names the three the game cannot size unevenly.
  [audit_scales.py](../../tools/upk/audit_scales.py) now reads them through it.
- The writer ([native_copy.py](../../tools/bake/native_copy.py) `collision_lost`, `uneven`) marks a copy sized
  unevenly whose mesh has one of those shapes, on a component and actor that collide: `collisionLost`, the meshes, in
  its copy's section.
- The Build ([build.py](../../tools/editor/build.py) `size_record`) says each one in its log as a warning, and keeps
  the count of sized copies with them in its light stage's record (`sizes`).
- The guide's Size section ([guide.html](../../tools/release/guide/guide.html)) says what the battle makes of a size:
  this, and the cover gap the compiler warns of.
- [research/editor-contracts.md](../../research/editor-contracts.md) section 19 has it.
- The findings register has F-318 (the cover gap) and F-319, and EXP-117 is the run's note.

Checked: [test_sized_copies.py](../../tools/bake/tests/test_sized_copies.py) (a FogPod copied at 2 by 1 by 0.5 in the
sized build: its section names the mesh; even, mirrored and convex cases name none) and
[test_build.py](../../tools/editor/tests/test_build.py) `SizeRecord` (the warning line from a written record);
test_audit_scales, the viewer suite's collision and guide tests, the repo suite.

Gaps: the page does not warn before a Build, since the export has no shape counts.
