### Reuse lighting setup across bands on busy maps

[Lighting workers](../../tools/bake/relight.py) group adjacent bands when there are enough independent surfaces
to fill the pool. Each gather keeps its original size. [Shadow rays](../../tools/bake/shadows.py) trace multiple
disk samples per call with bounded batches. The [texture writer](../../tools/bake/lightmap_writer.py) can use the
relight's in-memory arrays while it saves the compressed archive. [DXT1](../../tools/bake/dxt1.py) sums RGB errors
directly in channel order.

Checked 113 selected bake tests including [band order](../../tools/bake/tests/test_faster_bake.py)
and [visibility](../../tools/bake/tests/test_shadows_bounce.py). Compared ray origins, targets and visibility
against the previous code for point and directional lights, and 12,288 encoded blocks against the previous encoder.
The full railway build produced the same lighting file. No game test. Agent builds and their verification continue
through the existing commands. The saveArrays timing now measures only the remaining wait for the archive.
