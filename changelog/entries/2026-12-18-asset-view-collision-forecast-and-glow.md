### The asset view fades the model in the Collision view, forecasts tiles and cover, and sets a slot's glow

Three gaps of the asset view the last stage left (the asset library plan, L2a part 3, items 7, 8 and 10):

- **The Collision view fades the model** behind its solids, as the plan's design 2A draws it: each of the model's
  materials as a faint copy that writes no depth and casts no shadow, the solids drawn after it
  ([asset_view.js](../../tools/viewer/web/asset_view.js) `fadeModel`). Its hint stays while the view is on, a notice
  coming and going over it ([hints.js](../../tools/viewer/web/hints.js) `restingHint`), and sits between the rail and
  the model's panel, wrapped where they leave it little room, so at 800 pixels wide it no longer runs under the panel
  ([style.css](../../tools/viewer/web/style.css)).
- **The Collision section forecasts the tiles and cover** of one placement for the mode and cell being looked at: the
  tiles it fills and fills in part, the tiles round it that get cover and how many sides high and low, the floor it
  makes, and the tiles beside a filled one that get none because a side ends too far into its tile (F-318), with the
  pivot command that puts its sides on tile lines. Changing the mode or cell shows what it does to cover before
  saving; a changed size, pivot or flags is said to be forecast as saved. The server's
  `GET /assets/models/<id>/tiles.json?mode=&cell=` ([asset_page.py](../../tools/viewer/asset_page.py) `tiles`) runs
  `model_tiles.of_asset` ([model_tiles.py](../../tools/bake/model_tiles.py)), the forecast `mapmaker asset show`
  gives too ([asset_commands.py](../../tools/mapmaking/asset_commands.py) `tile_forecast`); the words are
  [asset_view_rules.js](../../tools/viewer/web/asset_view_rules.js) `tileLines`. No overlay is drawn on the stage.
- **A slot's glow strength** is shown and set in the Materials fold (a number from 0 to 16 under each slot's name, one
  undo step a change, saved by Save as `changes.slots`: [asset_writes.py](../../tools/viewer/asset_writes.py)
  `EDITABLE`, `_slot_glows`), and the stage draws the slot at it: the control's program, sliced once, has the
  constants `EmsValue` feeds marked to be worked out on the page from each material's own value
  ([asset_page.py](../../tools/viewer/asset_page.py) `live_scalar`; [scene_pieces.js](../../tools/viewer/web/scene_pieces.js)
  works them out from a material's first frame), and the asset view sets the page material's `EmsValue` as the edit
  changes, putting the saved one back on leaving. A slot whose shader here has no glow to follow (no game install:
  the plain material) is said to be drawn at 1.
- Contracts section 27d; [ARCHITECTURE.md](../../ARCHITECTURE.md)'s rows for the page's reads and the asset view.

Checked: [test_asset_writes.py](../../tools/viewer/tests/test_asset_writes.py) (the tiles route for each mode and
cell, its refusals, the same counts as `model_tiles.of_asset`, nothing written; a slot's glow saved, shown in the
record and its material's `EmsValue`, 1 taken out, a strength out of range, an unknown slot and another field
refused); [test_asset_page.py](../../tools/viewer/tests/test_asset_page.py) (the constants `EmsValue` feeds marked,
the others not; the page record's glow); [asset_view_test.mjs](../../tools/viewer/tests/asset_view_test.mjs) (a glow
typed, kept in range and never rounded, only a changed slot sent; the forecast's lines). Looked at headless on a test
server with a scratch store: the Collision view at 1280, 1024 and 800 pixels wide in two modes (the model faint, the
forecast saying boxes give 8 low sides and hulls none, the hint clear of the panel), and the Materials fold at glow 1
and 6 (the glowing parts brighter). The `assets` and `models` browser checks pass.

Known gaps: the forecast is of one placement on a tile corner at the saved size, pivot and flags; the tile overlay on
the stage is a later stage.

Agent use: an agent reads the same forecast with `mapmaker asset show <id>` (`data.tiles`) and sets a slot's glow with
`mapmaker asset set <id> --glow <slot>=<strength>`; the editor's routes are contracts section 27d.
