### Paint straight across the original ground on a New map

Use **Starter ground** on an original plane in the [piece panel](../../tools/viewer/web/starter_ground.js).
The [project](../../tools/viewer/projects.py) keeps one world-space field, including in recovery.
[Build](../../tools/editor/build.py) preserves plane ownership, movement and separate lighting.
The [layout](../../tools/bake/starter_surface.py) excludes detached or missing planes.
The [guide](../../tools/release/guide/guide.html#ground-paint) covers assignment and restoration.

Agents can inspect and verify the field with `mapmaker paint inspect KEY starter:ground --at X Y`,
then use the [document API](../../tools/mapmaking/skill/references/ground.md) or a change list.
Checked [agent operations](../../tools/mapmaking/tests/test_starter_paint_ops.py),
[persistence and geometry](../../tools/viewer/tests/test_starter_surface.py), browser save and reload,
Quick and baked builds, target release checks and an LWR battle in
[EXP-222](../../research/experiments/EXP-222-starter-ground-paint.md). The assignment covers a
flat New map's ground and the verified dirt and grass material.
