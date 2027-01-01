### Cast shadows from switchable point and spot lights

Quick and full builds now [trace visibility](../../tools/bake/live_shadows.py) from each surface
to the new lamps in the finished map, including copied headlights and prefab lights.
[The writer](../../tools/bake/live_lights.py) binds the result as native shadow maps
and checks each mip. The [shared reader](../../tools/upk/lighting_records.py) respects
the game's default for shadow factors, so a [foreign copy](../../tools/bake/native_copy.py)
keeps the headlight and moon records distinct. Existing stock lights keep their maps.

The [map](../../tools/mapmaking/map_doc.py) and [prefab](../../tools/mapmaking/prefab_doc.py)
group APIs describe the automatic shadows in `mapmaker api group`. Follow the
[installed skill](../../tools/mapmaking/skill/references/light-weather.md) to check
`lights.liveShadows` in the build's light stage. It lists the number of receivers and
any meshes without usable lightmap UVs. Those meshes keep their existing lighting.
The editor's local light preview omits these shadows. They are fixed at build time.

[EXP-275](../../research/experiments/EXP-275-switchable-shadows.md) compared two
LWR 3 battles on Bar. Behind each of two solid panels the pavement matched the
lamp-off level, while the sides stayed lit. Each lamp went out independently.
The quick and full builds agreed on all 52 top mips. Targeted bake, package,
editor, viewer, mapmaking, release and repository checks passed, including the
[wall regression](../../tools/bake/tests/test_native_lights.py) and [API check](../../tools/mapmaking/tests/test_map_doc.py).
Independent review checked the [guide](../../tools/release/guide/guide.html#groups-mixed)
at three window widths, its links, scrolling, keyboard navigation and Back.
No editor controls changed.
