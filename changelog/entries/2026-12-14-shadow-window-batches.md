### Group shadow searches at UV seams and skip empty lighting blocks

[Shadow searches](../../tools/bake/shadowmaps.py) compare neighbours in small groups with the original raster
limits and tie order. Narrow windows reuse a sliding grid and wide windows compare nearby groups of edge samples.
[Shadow rays](../../tools/bake/lightmap_texels.py) can request surface normals alone.
[DXT1](../../tools/bake/dxt1.py) emits the known encoding for all-black blocks in batches with many such blocks.
[Relighting](../../tools/bake/relight.py) keeps the single-piece path when banding is disabled.

Checked 169 selected bake tests, including [shadow geometry](../../tools/bake/tests/test_shadowmaps.py)
and [block order](../../tools/bake/tests/test_faster_bake.py). Compared distances and step counts on thirteen
real search windows with the previous search. No game test. Existing baked builds and their checks use the changes
through the same commands. No new setting or discovery step.
