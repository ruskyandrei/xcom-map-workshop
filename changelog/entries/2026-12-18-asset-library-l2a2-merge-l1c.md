### The asset library's editor windows take the model stage's collision modes, cells and light

Merged with the model stage (collision modes, glow, joined corners, light charts, detail levels):

- The asset view's Collision section offers the four modes the store takes and the Build makes (in the file, boxes,
  hulls, none, in `model_collision.MODES` order) and, for boxes, the cell (12, 24 or 48 units,
  `asset_store.COLLISION_CELLS`), each drawn in the Collision view as the server makes it, with its notes (a leak, a
  space a coarse cell closes, a file without helpers): [asset_page.py](../../tools/viewer/asset_page.py) (the record's
  `collision.modes` and `cells`; `GET /assets/models/<id>/collision.json?mode=&cell=`),
  [asset_view.js](../../tools/viewer/web/asset_view.js), [asset_view_rules.js](../../tools/viewer/web/asset_view_rules.js).
  An edit keeps the record's cell when only the mode changes.
- Import a model says the collision as the Build makes it (its boxes and cell, its leaks and closed spaces):
  [asset_writes.py](../../tools/viewer/asset_writes.py) `found_of`, [asset_words.js](../../tools/viewer/web/asset_words.js)
  `collisionRow`.
- The forecast moved to [asset_weight.py](../../tools/viewer/asset_weight.py) takes the model stage's light charts,
  collision cell and detail level, and gives the mesh's counts the map maker's `asset show` reports
  ([model_forecast.py](../../tools/mapmaking/model_forecast.py) stays the map maker's name for it). A quick build's
  placements carry the flat light each takes (KB-41), so the forecast counts the last build's light of an unchanged
  placement whether it was quick or baked, and says when it was a quick one's.
- Contracts section 27 and 27a say the modes, cells and the import's collision.

**Checked** by `viewer -k asset`, the node tests, `mapmaking -k test_placed_models -k asset_commands -k model`, and
`test_placed_models.BuiltEndToEnd` with `--pre-release`: the forecast of a built project, given that build, agrees
with the Build's measure within a tenth on disk and in memory (it did not before: a quick build's light was left out).

**Known gaps.** A slot's glow is shown nowhere in the asset view and is not set there: the materials stay read-only
(the page's material takes the slot's glow; the game's program read from the install is sliced at a glow of 1).
