### Restore initial floors and movement steps and warn about tall grids

[EXP-160](../../research/experiments/EXP-160-startup-grid.md) reproduced KB-76 before the changes.
[Map grid](../../tools/viewer/web/clear_map.js) and [compile](../../tools/editor/mission_edits.py)
warn from 21 levels. The crash remains open in [Known bugs](../../KNOWN-BUGS.md). No size is forced.
See the [guide](../../tools/release/guide/guide.html#mapgrid) and [findings](../../research/findings-register.md).

Removed KB-75 and KB-74. The [tile selection](../../tools/viewer/scene_metadata.py) and
[page](../../tools/viewer/web/floors.js) include top-only plates on level lines.
[Starting movement](../../tools/bake/start_tiles.py) rechecks steps into a replaced floor column.
[Package tests](../../tools/bake/tests/test_start_tiles.py) reproduced both failures and checked the
plate's nine floors, two-way steps and preservation of unrelated links. The fixes were tested offline.

Use mapmaker compile to see stage-levels-tall, then rebuild old maps and check build and play as in
[base maps](../../tools/mapmaking/skill/references/base-map.md) and
[ground](../../tools/mapmaking/skill/references/ground.md). Checked the [command](../../tools/mapmaking/tests/test_map_runs.py),
landing and startup checks, editor grid and prefab cases, both tile selectors, skill texts, guide and repo.
