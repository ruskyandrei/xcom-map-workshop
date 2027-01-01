### Explain zero falloff and show a clear height fog preview

[Game look](../../tools/viewer/web/atmosphere_shader.js) and
[Fog and colour](../../tools/viewer/web/atmosphere_settings.js) now
flag the unreliable zero setting without changing the saved value.
[Compile](../../tools/editor/atmosphere_edits.py) and
[settings show](../../tools/mapmaking/map_settings.py) check inherited fog
too. [Build](../../tools/editor/build.py) sends fog and blocked landing
warnings to a [separate list](../../tools/viewer/web/build_play.js).
Removed the misleading preview, KB-231, from [known bugs](../../KNOWN-BUGS.md).
[EXP-277](../../research/experiments/EXP-277-zero-falloff.md) records
the renderer limitation and the three lab controls.

Use `mapmaker api fog`, `mapmaker settings show <key> --json` or
`mapmaker compile <key> --json`. See [lighting guidance](../../tools/mapmaking/skill/references/light-weather.md)
and the [guide](../../tools/release/guide/guide.html#fog-colour).
[Shared cases](../../tools/viewer/tests/height_fog_cases.json), command
and Build tests passed. Independent review covered keyboard, drag, presets,
undo, reset, reopening, builds and guide navigation at three widths.
Moving the note below Fog kept it visible without shifting the slider.
Rechecked the short window, including combined warnings.
