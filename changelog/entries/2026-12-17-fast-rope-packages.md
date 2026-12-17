### Keep fast-rope landings in builds and map packs

The [intro writer](../../tools/editor/rope_intro.py) moves the Police Station fast-rope
cinematic with the first landing's frame. It uses the [existing writer](../../tools/bake/intro_copy.py)
for the map switch, position, yaw and ending. A mission with its own fast-rope landing keeps a
separate [package name](../../tools/viewer/outputnames.py) through [import](../../tools/viewer/map_import.py).
[Pack export](../../tools/viewer/manager.py) keeps donor copies intact when sharing the stock
intro would restore the wrong scene.

Agents can find the `intro` change in the installed [missions reference](../../tools/mapmaking/skill/references/missions.md).
Apply `{"op":"intro","kind":"rope"}` and check the compile report's `skyranger.rope` frame.
The build manifest's `replaceStreams` should point the dropship record at a fast-rope package.

Checked the [mapmaker round trip](../../tools/mapmaking/tests/test_project_edit_missions.py),
[the written cinematic](../../tools/editor/tests/test_rope_intro.py) against the game package,
[import naming](../../tools/viewer/tests/test_map_import.py) and [pack files and records](../../tools/viewer/tests/test_manager.py).
These are offline checks. The cinematic uses the first landing even if the squad starts elsewhere.
