### The asset view's Tiles view: a model's tiles and cover drawn on the floor

The asset view has a second view of its own, beside Collision (asset library stage L2b, item 5).

- **Tiles** (Shift+I) is a row of the Views list, shown only while a model is open. It draws on the stage's floor what
  the Collision section's forecast says in words: tiles filled (red), filled in part (dotted red), floors on the model
  (teal), each side's cover as a shield (high whole, low half) and the tiles beside a filled one that get no cover
  from it (dotted amber, F-318).
- The forecast is for the saved size, pivot and flags, and for the collision mode and cell being looked at. Choosing
  another mode or cell redraws it, and the model shows faint.
- R, or the section's Turn (0°, 90°, 180°, 270°), shows the forecast of a placement turned a quarter, with the model
  turned on the stage. The move gizmo and size handles are put away while it is turned.
- The drawing is Tactical Preview's Inspect drawing: [`tactical_overlay.js`](../../tools/viewer/web/tactical_overlay.js)
  gains `forecast`, which marks every tile at once. [`asset_tiles_view.js`](../../tools/viewer/web/asset_tiles_view.js)
  turns the server's answer into its rows.
- The server's `tiles.json` takes `turn` and answers each tile's row: [`asset_tiles.py`](../../tools/viewer/asset_tiles.py),
  [`asset_page.py`](../../tools/viewer/asset_page.py) `tiles`, and
  [research/editor-contracts.md section 27e](../../research/editor-contracts.md).
- The row and its switch are in [`views.js`](../../tools/viewer/web/views.js) and
  [`editor_state.js`](../../tools/viewer/web/editor_state.js), the hint line in
  [`hints.js`](../../tools/viewer/web/hints.js), and the asset view's part in
  [`asset_view.js`](../../tools/viewer/web/asset_view.js).
- Finding F-670: about a tile corner, a quarter turn turns the forecast with the model, so the turn shows where its
  covered sides land, not other cover.

**Checked:**

- [`test_asset_tiles.py`](../../tools/viewer/tests/test_asset_tiles.py): an L-shaped model's forecast at each turn is the
  unturned one turned, and a turn that is not a quarter is refused.
- [`asset_tiles_view_test.mjs`](../../tools/viewer/tests/asset_tiles_view_test.mjs): the rows and cells the overlay
  draws.
- A headless look on a test server: the view drawn at 0° and at 90°.
- The `viewer` tests on the asset page, the `node` suite and the `repo` suite pass.

**How a user and an agent find it:**

- A user finds Tiles in the Views list (Shift+I) and in the Collision section's Show on the floor; the hint line names
  R.
- An agent reads the same forecast with `mapmaker asset show` (unturned), or the route with `turn`, and reads
  `viewer.assetView.info()` in a page check.

**Known gaps:**

- The browser check that draws and redraws it comes with this stage's browser checks.
- The forecast keeps the pivot on a tile corner; a pivot on a tile's edge is not offered.
