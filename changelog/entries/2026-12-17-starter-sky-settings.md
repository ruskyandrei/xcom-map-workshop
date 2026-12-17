### Set the time of day and sky on flat New map starters

[Sun, moon and sky](../../tools/viewer/web/sun_rules.js) now recognises a prepared
starter's single static directional light. The [preview](../../tools/viewer/web/lighting.js),
[settings summary](../../tools/mapmaking/map_settings.py) and
[compiler](../../tools/editor/light_edits.py) use the same selection rule, also in
[sun_curve.py](../../tools/viewer/sun_curve.py). Other maps still require a dominant light.
[Build](../../tools/editor/build.py) writes the selected sky, sunlight and skylight.
The [light writer](../../tools/bake/native_lights.py) checks both lights and the
[baked build](../../tools/bake/native_copy.py) recalculates the static sunlight on the ground.
The original starter files and recipe stay unchanged.

The [lighting guide](../../tools/mapmaking/skill/references/light-weather.md) covers
`mapmaker settings time` and `mapmaker settings show`. Checked the [page rules](../../tools/viewer/tests/sun_rules_test.mjs),
[compiler](../../tools/editor/tests/test_compiler_sun.py), mapmaker settings and repository
checks. Reopened a disposable Quick Build and a baked Build. Both visible domes used the
chosen Noon sky, both lights held the requested values and the bake reported a ground
lighting change. Quick Build keeps the original ground lightmaps. Changing the sky needs
the scanned piece library. In-game lighting was not checked here.
