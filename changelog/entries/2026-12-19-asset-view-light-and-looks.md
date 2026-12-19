### The asset view: Bake preview, the stage's light, Source look, Game camera and the Lightmap view

The asset view gains what the asset library plan's stage L3b asks of it (9.1 to 9.4, decision D18). It shows a model
lit as a baked Build lights it, under the stage's own sun or a map's light, beside its own file as a glTF viewer draws
it, from the battle camera, and with the Build's lightmap layout drawn on it.

- **Bake preview** ([`asset_bake.js`](../../tools/viewer/web/asset_bake.js), rules in
  [`asset_bake_rules.js`](../../tools/viewer/web/asset_bake_rules.js)). The dock's Light group has a Bake preview
  button and the light chip. The button's tip gives the expected time before a bake runs.
  - A press sends the view's unsaved edits, its stage light and its turn to the server (`bake_preview.py`). The chip
    shows Baking with its percent and a Cancel button. Once the preview is ready the model is lit by it in the Game
    look, part by part.
  - The preview's light is a stage instance of [`baked_light.js`](../../tools/viewer/web/baked_light.js)
    (`createBakedLight` with `stage`). Its atlases are its own uniform values, lent to the shared ones only for the
    view's frames (`hold`), so the map's baked light is never written. Its sun is in its lightmaps, so its parts take
    no live sun (mark 3), and the live test light is off while it lights the model.
  - Opening a model, and every change, only looks for a kept preview of exactly those inputs. Nothing is built
    unless asked.
  - When the size, pivot, a glow, the collision, the density, the flags, the sun, the test light or the turn differ
    from the preview's, the preview is stale. The model is then lit live, and the chip's tip and line name what
    changed.
  - A model saved again or reimported makes the preview stale. Switching to another model cancels a running job, and
    a late answer for another model or for other inputs lights nothing.
  - After a Bake preview the Tiles view reads that build's own tiles, and the Collision section says so. Without
    one it shows the forecast and says it is a forecast.
- **The stage's light** ([`asset_stage_light.js`](../../tools/viewer/web/asset_stage_light.js), rules in
  [`asset_stage_rules.js`](../../tools/viewer/web/asset_stage_rules.js)). The dock's Light group chooses between
  Stage and As in map.
  - **Stage:** the blank stage's own sun, with the time-of-day curve's noon colour and brightness. A click on its
    marker gives a gizmo of two rings, one for its heading and one for its height. A dim fill stands in for what the
    floor bounces (the stage has no sky light), and there is no fog or grade.
  - **As in map:** the open map's sun or moon, sky light, fog, grade and bloom, as its view draws them.
  - The map's local lights are off either way, because their scenery is not on the stage. The dock's tip says what
    is not reproduced.
  - The test light: a click on its bulb gives a move gizmo. The Light section switches it on and off and sets its
    colour and brightness.
  - The sun and the test light follow the Snap setting (Snap off: as dragged, nothing rounded). A Bake preview takes
    the sun at the game's whole rotation units, and the view keeps the angles as set.
  - All of this is kept for the session and never written into the asset.
  - [`view_gizmo.js`](../../tools/viewer/web/view_gizmo.js) gains `tilt`: two rings in a frame of the view's own,
    their change a world turn.
  - [`game_look.js`](../../tools/viewer/web/game_look.js) gains `atmosphereFor`, through which the stage sets its
    own atmosphere (none).
- **Source look and Compare** ([`source_look.js`](../../tools/viewer/web/source_look.js)). Source is the Look's third
  choice while a model is open.
  - It draws the model's own file with three.js's glTF loader and standard materials, under an even studio light,
    with no environment map.
  - Compare puts a divider in the view, dragged by its grip: the Source look on its left, Game or Neutral on its right.
  - The record's new `source` ([`asset_page.py`](../../tools/viewer/asset_page.py)) gives the file's address, by its
    SHA-256, and the page's frame of it.
- **Game camera** (the dock, or C; [`game_camera.js`](../../tools/viewer/web/game_camera.js)) puts the view in the
  battle camera's pose, from the game's script defaults as `tools/shapes/sheets.py` reads them:
  - 38.25° down, 70° across and 1256 units from the model's foot;
  - each press turns it 45°, as the game's turns do, and F frames the model again.
  - `tests/twin_constants.json` `gameCamera` holds the page's numbers and sheets.py's to the same values.
- **Lightmap view** (Shift+M, a row of the Views list while a model is open;
  [`asset_lightmap_view.js`](../../tools/viewer/web/asset_lightmap_view.js), rules in
  [`asset_lightmap_rules.js`](../../tools/viewer/web/asset_lightmap_rules.js)).
  - It draws the Build's own chart layout on the model at the density chosen, saved or not: a checker cell a texel,
    a tint for each mesh, and the chart edges in red.
  - [`model_light.py`](../../tools/viewer/model_light.py) takes `?density=`, and its record now gives the Build's
    counts.
- **Notes** list the conversions the Build makes and nothing the Collision or Materials sections already say.
  - From the file and each slot ([`asset_page.py`](../../tools/viewer/asset_page.py) `conversions`): a detail level
    left out, triangles of no area, a see-through or cut-out surface drawn opaque, a double-sided one drawn from its
    front only, its occlusion, metal or vertex colours.
  - The Build's mesh: its corners joined into vertices and its meshes cut. The collision notes are no longer repeated
    there.
- **The Bake preview server, since its first entry:**
  - A look that finds nothing kept answers `{state: none}`, not 404.
  - The stage takes no sky: the blank stage has no sky light to set.
  - A job builds in a short work folder of its own (`start_pinned`'s `work`, as a prefab test's: KB-12).
  - A preview keeps only the model's own records and atlases.
  - The built tiles follow model_tiles' rules for filled and in part.
- **Checked by** `asset_bake_rules_test.mjs`, `asset_stage_rules_test.mjs`, `asset_lightmap_rules_test.mjs` and
  `game_camera_test.mjs`, and by the twin constants on both sides. The shared stage cases
  ([`bake_stage_cases.json`](../../tools/viewer/tests/bake_stage_cases.json)) are made by the page and taken
  unchanged by `bake_preview.py`, and one of them gives back the blank stage's own light's rotation. A new
  `test_asset_page.py` case covers the notes and `source`.
  - On a test server with a scratch cache, headless: the fixture crate baked in 9 s, found kept on the next open,
    stale when the sun turned and current again when it turned back; Source, Compare, Game camera and the Lightmap
    view were drawn. The pictures went to `.scratch/l3b-shots` in the main checkout and are not committed. The
    browser checks come in the next change.
- **For agents:** every part is on the test hook (`viewer.assetView.info()`: `stage`, `bakePreview`, `source`,
  `lightmap`, `camera`, `builtTiles`, `notes`, and `stageLight`, `bake`, `sourceLook`, `gameCamera()`, `setCompare()`,
  `setLightmap()`). `mapmaker shots asset` takes the pictures (next change).
- **Known gaps:**
  - The stage's floor is drawn live under a Bake preview: the bake's floor is the blank map's own ground, which the
    view does not draw.
  - As in map takes the map open beneath the model; another map is chosen by opening it.
