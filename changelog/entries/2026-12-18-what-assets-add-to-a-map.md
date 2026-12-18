### A build measures what the user's assets add to its map

After its last stage, compression, a build that places models reads its final package back and writes into its
manifest what each asset adds (`assetWeight`), and says it in one line of the build log (the asset library plan, 10.8,
its measured side).

- [model_weight.py](../../tools/bake/model_weight.py) `measure`: for each asset its exports by kind (each distinct mesh
  with its body setup, each slot's instance, each distinct texture's mips, each placement's own lightmaps and shadow
  map), a texture shared by slots or assets once, a mesh once a distinct scale, light once a placement; `disk`, those
  exports compressed alone by the Build's own compressor (lzo1x in 128 KiB blocks), and `memory`, their bytes as the game
  holds them (custom textures never stream, so every mip counts). `weigh(rows, data_of)` is the same count from rows and
  a reader of bytes, which a forecast can share; `line` is the log's line.
- [build.py](../../tools/editor/build.py) `weigh_assets`, after `compress`, from the copy tool's record of what it
  wrote.

Checked: [test_model_build.py](../../tools/bake/tests/test_model_build.py) `Weight` builds the install's URB_Bar
with a model of noise textures placed twice (once mirrored) and with the same donor copied plainly instead, compresses
both with the Build's compressor, and holds the table's disk figure to the difference of the two files within a tenth;
`run_tests.py editor -k test_build`.

Known gaps: no forecast and no UI yet (the Build panel's figures are a later stage's); a quick build's even light has
no texture of its own, so its light counts nothing.

Agent use: the manifest's `assetWeight` and the build log's `assets weigh ...` line.
