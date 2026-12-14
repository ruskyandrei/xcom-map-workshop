### Fit independent lightmap blocks on up to four threads and reuse geometry

The [lighting writer](../../tools/bake/lightmap_writer.py) shares one pool across a write. The
[DXT1 encoder](../../tools/bake/dxt1.py) sends only large batches to it and joins them in submission order.
Texture reads, atlas edits and package writes stay in their original order.

For [copied pieces](../../tools/bake/native_copy.py), [light membership](../../tools/bake/native_lights.py)
and [receivers](../../tools/bake/relight.py), reuse the [mesh extrema](../../tools/bake/lightmap_texels.py)
under identical linear transforms. [Bounce visibility](../../tools/bake/shadows.py) can omit normalising a zero
offset. [Tile queries](../../tools/bake/tile_world.py) reuse triangle bounds and a bounded set of face projections.
[Tile tests](../../tools/bake/tests/test_tile_rule.py) check both box and line queries. Compared the links of 5,122
floor tiles before and after, with identical results.

Checked selections of 108 and 287 bake tests, including [serial and threaded byte comparisons](../../tools/bake/tests/test_faster_bake.py)
across mip and chunk boundaries. Timed one, four and six threads on the same lighting arrays. Four and six were
close and both faster than one, with identical bytes. No game test. The editor and `mapmaker build` use these changes automatically,
including the geometry improvements in quick builds. No new option.
