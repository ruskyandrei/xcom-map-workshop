### Enable continuous rain on New maps

[Map settings](../../tools/viewer/web/atmosphere_settings.js) offers **Continuous rain (game only)**
under Fog and colour. The optional [project setting](../../tools/viewer/projects.py) survives saves,
recovery and undo. It defaults to off. The [compiler](../../tools/editor/compiler.py) rejects the
option on existing game maps. Quick and full [builds](../../tools/editor/build.py) add and check
the [intro weather actors](../../tools/bake/native_rain.py) after lighting and before compression.
The manifest records the source, settings and volume. Background sound stays independent.

Agents can find [`mapmaker settings rain <key> on`](../../tools/mapmaking/map_settings.py) in settings
help and the [weather guide](../../tools/mapmaking/skill/references/light-weather.md#weather).
Use `off` to remove the setting and `mapmaker settings show <key>` to check it. A generator
can use [`d.set('rain', True)`](../../tools/mapmaking/map_doc.py).

Checked [command saves and readback](../../tools/mapmaking/tests/test_map_settings.py),
[web state](../../tools/viewer/tests/project_rain_test.mjs), [build safeguards](../../tools/editor/tests/test_native_rain.py),
compiler refusals, project validation, skill texts and repository checks. A local New map opened with
rain selected and passed quick and baked builds. Verified the active actors, volume, unchanged
tactical data and source references offline. The editor cannot show falling drops. Visibility,
indoor fading and lighting still need a live game test.
