### The page takes a model's collision as boxes or hulls, with its cell and each slot's glow

The model stages' two branches met here: an import's collision is now filled boxes unless the file gives helpers, and
the page's record of a model read every solid as a hull.

- [asset_page.py](../../tools/viewer/asset_page.py): `solids_of(geo, mode, cell)` gives a box its twelve triangles
  (`BOX_TRIANGLES`, by `model_collision.corners_of`'s corner numbers) and a hull its own; the record's `collision`
  gains `cell`; a slot's page material takes the slot's glow strength (`EmsValue`) where its record gives one.
  `PAGE_VERSION` is 2, so the page files kept in a cache are made again.
- [test_asset_page.py](../../tools/viewer/tests/test_asset_page.py): a model's solids are triangles inside its box
  for both modes.

Checked on the merged tree: `repo`, `node`, `viewer -k asset`, `viewer -k model`, `bake -k model`, `editor -k model`,
`mapmaking -k placed_models`, `-k asset` and `-k skill_texts`, `release`, and the `models` and `builder` browser checks
on test servers with scratch folders.

For an agent: `GET /assets/models/<id>.json` gives `collision: {mode, cell, solids}`; nothing in `mapmaker` changes.

Known gap: where the game's shader is read, the page's program for a slot is still sliced at a glow of 1, so a slot
with another glow strength is drawn at 1 until the asset view's materials are built.
