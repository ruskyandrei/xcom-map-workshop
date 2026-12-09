### The EXALT capture points and radar arrays drawn in every view, picked in the normal view, with the tile grid round them

A data recovery's encoder and transmitter and the radar arrays now behave more like pieces: their models are drawn in
every view once they stand in the map, a click on one in the normal view picks it, and the tile grid goes round a
picked one as round a selected piece.

- **Drawn in every view** ([spawns_wiring.js](../../tools/viewer/web/spawns_wiring.js) `modelsNow`,
  [exalt_models.js](../../tools/viewer/web/exalt_models.js)): the EXALT parts of the header's mission drawn as models
  (an added mission's once placed, none deleted) are drawn whatever the markers show: the normal view with its
  Spawn points and objectives switch off, the Spawns view and the other views. Before, they showed only where their
  markers did.
- **Picked in the normal view** (`exaltModelAt`, [app.js](../../tools/viewer/web/app.js)'s click): a click on a model
  picks it, switch or not, unless a piece stands in front of it. A capture point of the map's own level is its
  stream's piece, so a click on that piece picks the capture point, not the stream's piece. Picked, it has its
  arrows (the mission gizmo, in the Snap setting's steps) and its panel (`pickShown`: the picked marker counts as
  shown in the normal view while it is such a model); a click elsewhere or Escape lets it go.
- **The tile grid** ([cutaway.js](../../tools/viewer/web/cutaway.js) `tileTargets`; `exaltPickedRoots`,
  `rootOf`): with no piece selected, the grid goes round the picked models, in the EXALT view and the normal one,
  their tiles filled and the readout counting them, and it follows them through a drag.
- `exalt_models.js` `modelHit` gives the hit's distance too; the test API's `exaltModelAt`
  ([test_api.js](../../tools/viewer/web/test_api.js), [viewer_api_names.json](../../tools/viewer/tests/viewer_api_names.json)).
- The guide's tile grid notes, View options' Tile grid, the EXALT view's section and the mission objects paragraph;
  [ARCHITECTURE.md](../../ARCHITECTURE.md)'s EXALT row.

**Checked:** the `exalt` browser check ([browser_exalt.py](../../tools/viewer/tests/browser_exalt.py)):
- on the Police Station, with the floors cut to the first storey, a click in the normal view on a capture point's
  stream piece picks the capture point, with its arrows, no piece selected and the grid filling one tile;
- on the Liquor Store, the grid goes round an array picked in the EXALT view;
- out of the view with the switch off, the array's model stays drawn, and a click on it picks it (arrows, panel,
  grid); a click beside it lets it go.

A picture of the normal view showed the array's model, picked, with its arrows and panel, and the grid round it
("1 tile + 6 at the edge · level 0"). The suites passed. Not played in the game; the game is unchanged.

**Gaps:**
- The models drawn by their own layer (an array, an added mission's capture point) are not cut by the floor cutaway
  or Interior, as the markers they replace were not.
- In the normal view a model is picked alone: Shift or Ctrl+click and box select don't add it to pieces.
