### A breaking model's wreck and the effects it brings count in a map's weight

What the user's assets add to a map now counts what breaking models bring, measured after a Build and forecast before
it, each once a map:

- **Measured** ([model_weight.py](../../tools/bake/model_weight.py), weight version 4): each wreck's mesh and body
  setup, a row of the wreck's asset (`wreckOf` the model that leaves it), its pictures and instances as any model's;
  a lit wreck's own shadow map with the placement's light; and a new kind, `effect`: the effects and sounds the Build
  brought for breaking models into a map that lacked them, read back by the paths the staging brought
  ([transplant.py](../../tools/bake/transplant.py) `_bring_break_assets` now lists them;
  [build.py](../../tools/editor/build.py) passes them in), with the first asset by id that plays each.
- **Forecast** ([asset_weight.py](../../tools/viewer/asset_weight.py) `forecast_box`): the wreck's row at the scales
  of the placements that leave it, and each offered preset's effects and sounds at their measured cost
  ([break_presets.py](../../tools/bake/break_presets.py) `BRING_BYTES` and the new `BRING_DISK`: each closure from its
  donor map compressed as the Build stores a block, measured on the install), left out where the map, read on the
  install, holds it.
- The page's words name the new part ([asset_words.js](../../tools/viewer/web/asset_words.js): effects and sounds).

Checked with the editor suite's `test_compiler_model_breaks` (a compiled project built on URB_Bar: the measured wreck
rows, once a variant with their body setups, against the forecast's, meshes within a tenth and pictures byte for
byte; the car blast's effects in the forecast), the viewer suite's `test_asset_breaks` (`BroughtEffects`) and `weight`
tests, the bake suite's `model` tests and the node `asset_words` test.

Agent use: the weight box through the server's `POST /assets/weight` and a build's manifest `assetWeight`, as before;
`mapmaker asset show` and the Build's log line include them.
