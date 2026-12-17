### Choose New map dimensions, resize without clearing and change missions

The [map browser](../../tools/viewer/web/new_map.js) takes whole tile counts and levels
alongside the square presets. [Starter generation](../../tools/viewer/blank_source.py)
handles partial ground pieces. [The landing](../../tools/bake/starter_landing.py) turns to
fit shallow layouts. [Map grid](../../tools/viewer/web/map_grid.js) can shrink an existing
New map without clearing it. [Build](../../tools/editor/build.py) adjusts the cursor floors
and gives extra ground pieces separate lighting when baking.

[Map → Missions](../../tools/viewer/web/clear_map.js) starts with Abduction and offers
Terror, Data recovery and Covert extraction. [Independent record checks](../../tools/viewer/map_identity.py)
still apply. UFO and Council bomb records require variant names. The [guide](../../tools/release/guide/guide.html#new-map)
covers the limits and how to keep a landing inside the grid.

Agents can find `mapmaker blank --size` through [help](../../tools/mapmaking/blank_maps.py)
and set `stage` and `missions` in a [generator](../../tools/mapmaking/skill/references/base-map.md#resize-and-change-missions).
Verified the [workspace flow](../../tools/mapmaking/tests/test_blank_workspace.py), editor,
compiler, floor generation, browser controls, save and reopen, and real package readbacks.
See [EXP-175](../../research/experiments/EXP-175-new-map-sizes-and-missions.md) for results.
The new combinations have no campaign battle check.
