### The paint catalogue: how each high-ground material mixes its layers (made shells audit A8), and the two audits' notes

The first paint catalogue, [tools/bake/looks/paint.json](../../tools/bake/looks/paint.json), for the made shells
plan's ground role (stage S6): one record per material instance the game's high ground draws with (15, and
RocksRiver_VertPaint: 16 records), read offline.

- [made-shells-paint.py](../../research/evidence/made-shells-paint.py) takes each instance's compiled colour program
  (the likeness export's from the editor's cache, else sliced from the install's shader cache as the export slices
  it), reads it as a formula (its layers, base first, and the weight that mixes each in, naming the vertex colour's
  channel), checks it on numbers (tools/viewer/shader_eval.py: each texture's colour at 0 and 1), lists the colour
  textures its parameters name and its shader never samples, and weighs each layer by slope on the painted colours
  the high-ground audit found on the game's own pieces (a mask-mixed instance on its pieces' own UVs). Output:
  [made-shells-paint-2026-12-04.json](../../research/evidence/made-shells-paint-2026-12-04.json) and the catalogue
  (layers with texture, channel, direction and weight, layers named and not drawn, slope ranges, UV channels, the maps
  and pieces read).
- [test_paint_catalogue.py](../../tools/bake/tests/test_paint_catalogue.py): the file is well formed, every layer is a
  texture its shader samples, a channel only on a layer the vertex colour mixes, none of the named-and-not-drawn
  sampled; RocksRiver_VertPaint keeps what F-167 read (Dirt, Grass by red, Leaves by green, no Rock), and
  RockPlateaus_Ground the same order with a rock texture as its Dirt.
- The notes of both audits (A7, the high ground as shapes, and A8), with what they mean for the ground role and the
  findings they propose: [made-shells-ground-audits.md](../../research/made-shells-ground-audits.md).

Checked: the catalogue test (bake suite, `-k paint_catalogue`), the repo suite. No tool reads the catalogue yet; what
the game does with a made mesh's painted colours is experiment E12's.
