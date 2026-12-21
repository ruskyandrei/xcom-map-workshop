### Reuse complete painted ground layouts on repeat builds

The [paint writer](../../tools/bake/baked_writer.py) can reuse one surface's entire grid of
linked mip levels, including the clean cells that reuse the original material. The
[cache](../../tools/bake/paint_layout.py) keys on the full shape, ordered paint, mapping,
effective UVs, active source pixels, rendering code and paint quality. The
[sampler](../../tools/bake/baked_pages.py) still validates the recipe and resolves the actual
inputs on a hit. [Section order](../../tools/bake/paint_reuse.py) and
[material bindings](../../tools/bake/custom_materials.py) are rebuilt for each package.

Under `<cache>/materials/baked-layouts` an entry holds only a checked grid mask and DXT bytes.
Writes replace files atomically. Entries larger than 64 MiB are skipped, and crossing 512 MiB
evicts the least recently used files. Preview pictures stay separate. This saves repeat Build time
for Quick and full builds. Package contents and the editor and mapmaker controls are unchanged.
Build timings count `paintLayoutsMade` and `paintLayoutsReused`.

Checked [cold and warm layouts](../../tools/bake/tests/test_paint_layout.py), changed sources,
edge strokes, ordering, mapping, quality, invalid files, eviction, failed replacement, the
[ground writer](../../tools/bake/tests/test_paint_reuse.py), texture ground and repository checks.
No game run.
