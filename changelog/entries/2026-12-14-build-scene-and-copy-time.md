### Spend less time copying pieces and preparing lighting

[Copying](../../tools/bake/native_copy.py) reuses immutable atlas dimensions, map lights and volume templates, visits
overlapping rebuild columns once and reuses the [start tile](../../tools/bake/start_tiles.py) queue. The
[package writer](../../tools/upk/package_grow.py) indexes appended name numbers, [donor imports](../../tools/bake/transplant.py)
reuse resolved paths and [column matching](../../tools/bake/frac_columns.py) computes each pose once.

[Relighting](../../tools/bake/relight.py) groups removed triangles, filters candidate receivers before the exact
shadow test and shares read-only geometry between workers. The [rasteriser](../../tools/bake/lightmap_texels.py)
and [DXT1 encoder](../../tools/bake/dxt1.py) work in batches, keeping triangle precedence and block boundaries.
[Texture reads](../../tools/upk/lighting_records.py) check external file size once per texture.

Checked the repo suite and 275 selected bake and package tests (the optional map ring was off). Compared quick
packages for two projects and full packages and lighting files for three with their previous builds, byte for byte.
No in-game check. The same quick and baked builds run through the existing `mapmaker build` interface and produce
the same build reports. No command, discovery or skill text changed.
