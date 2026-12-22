### Restore rain sound, thunder and lightning to the intro storm

The [rain build step](../../tools/bake/native_rain.py) now uses the intro's moderate storm in
both quick and baked builds. It keeps the native sound collection loaded and gives lightning
a dim reference light that the game can brighten. The previous custom settings silenced rain
and thunder and reduced the lightning multiplier to zero. The map's own lights and choice
of background sound stay in place.

The [editor](../../tools/viewer/web/index.html), [command help](../../tools/mapmaking/map_settings.py)
and [weather guide](../../tools/mapmaking/skill/references/light-weather.md) describe the flashes.
Agents can enable them with `mapmaker settings rain <key> on`, check `mapmaker settings show <key>`
and inspect the rain record in the build manifest. The [build tests](../../tools/editor/tests/test_native_rain.py)
check cue graphs, embedded audio, the light and the retained World references after compression.
The [command tests](../../tools/mapmaking/tests/test_map_settings.py) check the saved setting and
the storm description. Confirm volume, timing and flash visibility in a fresh battle.
