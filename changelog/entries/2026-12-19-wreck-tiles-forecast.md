### A wreck's tiles are forecast with its top a floor, before any build

What is left after a model breaks is forecast as the game rebuilds its tiles at the break (F-715): the wreck's
collision moved by the model's wreck offset, at the placement's signed scale and turn, on the ground where the whole
model stood, with the breaking actor's flags and its top a floor, so a unit stands on a low wreck and the tiles beside
it take the cover its edges give.

- [model_tiles.py](../../tools/bake/model_tiles.py): `of_wreck`, `wreck_solids` and `wreck_roles`, over the same tile
  emulation as a whole model's forecast.
- The compiler ([model_breaking.py](../../tools/editor/model_breaking.py)) notes it for each breaking placement on a map
  with a tile grid (`model-wreck-tiles`: the tiles filled, the cover and the floors).
- The asset page's tiles route takes `wreck=1` ([asset_page.py](../../tools/viewer/asset_page.py) `tiles`): the
  wreck's rows and counts as the Tiles view's, or why there is none (it stays whole, leaves nothing, or its wreck
  can't be read). The model's JSON carries its record's `breaks`.

KB-122 (the forecast gave low cover where the game makes a floor) is fixed and taken out of
[KNOWN-BUGS.md](../../KNOWN-BUGS.md). KB-135 is added: one tile beside a mirrored wreck read no cover in EXP-194 where
the forecast gives high, left for the next game run.

Checked with the viewer suite's `test_asset_breaks` (`WreckTiles`: a block whose low slab wreck gives floors on top and
low cover beside, the offset's turn, the words when it leaves nothing or stays whole), the editor suite's
`test_compiler_model_breaks` (the note for each placement), and the `tiles` tests of the viewer and bake suites.

Agent use: `GET /assets/models/<id>/tiles.json?wreck=1` and the compile report's `model-wreck-tiles` notes; the map
maker's `asset show` says it in a following change of this stage.
