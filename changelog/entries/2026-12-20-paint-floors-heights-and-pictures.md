### Paint breakable floors, layered high ground and custom textures

The [piece panel](../../tools/viewer/web/ground_paint_wiring.js) now covers
[starter leaves](../../tools/bake/starter_draw.py), [floor wear](../../tools/bake/slab_wear.py),
[separate ground tops](../../tools/bake/shell_paint.py), [tiled materials](../../tools/bake/paint_tiles.py)
and [baked pictures](../../tools/bake/baked_pages.py). A saved stroke keeps its path when changing
detail. The [preview](../../tools/viewer/web/paint_materials.js) and
[asset exchange](../../tools/viewer/asset_exchange.py) keep the selected pictures and revisions.
The [guide](../../tools/release/guide/guide.html#ground-paint) shows the controls and their limits.

Agents can find targets with `mapmaker looks ground paint` and `mapmaker looks slab paint`,
inspect a chart or layer with `mapmaker paint inspect`, and change a path, palette or detail via
[the document API and change lists](../../tools/mapmaking/skill/references/ground.md).
Verified [brush records](../../tools/viewer/tests/paint_receivers_test.mjs), mesh and
[compressed output](../../tools/bake/tests/test_baked_pages.py), stroke replay and
[performance](../../tools/viewer/perf_probe.py), installed agent workflows, clean prefab
transfer, map packs, the guide, browser and LWR battle checks in
[EXP-223](../../research/experiments/EXP-223-terrain-paint-stress.md) and
[EXP-224](../../research/experiments/EXP-224-painted-surfaces.md).
Other shader variants, roofs and joined baked pieces remain outside this set.
Recorded KB-210 for dark bands on original starter ground outside a raised patch.
