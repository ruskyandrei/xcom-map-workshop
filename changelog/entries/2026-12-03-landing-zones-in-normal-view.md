### Landing zones among the Normal view's switches, and the tile grid under a picked zone

Landing zones were shown or hidden from View options and picked only in the Landing zones view. Now:

- The Normal view's list in the Views flyout has a **Landing zones** switch beside Lights, Floor boxes, Effects and
  sounds, and Spawn points and objectives, in place of View options' row (the same remembered setting, on at first).
  With it on, a click on a zone's number picks the zone in the normal view, and so does a click on one of its soldier
  points, ahead of the piece behind it or lying on it lower than half a storey (a puddle decal on the tutorial's
  street). The faint evac zone picks nothing there, so the floor under it stays the floor's. The picked zone has its
  gizmo, its panel and its keys (Delete, Ctrl+C, Ctrl+D, `[` and `]`, Escape), as in the Landing zones view. A piece,
  a spawn point, box select or another view lets it go. Ctrl and the wheel step through zones with the pieces.
  [zones_wiring.js](../../tools/viewer/web/zones_wiring.js) (`setNormalZones`, `showLandingLayer`, `zonesPickedHere`,
  `pickZone`, `zoneHit`), [editor_state.js](../../tools/viewer/web/editor_state.js) (`normalZones`),
  [app.js](../../tools/viewer/web/app.js) (the click), [views.js](../../tools/viewer/web/views.js),
  [selection.js](../../tools/viewer/web/selection.js), [spawns_wiring.js](../../tools/viewer/web/spawns_wiring.js),
  [buildings_wiring.js](../../tools/viewer/web/buildings_wiring.js), [pick_step.js](../../tools/viewer/web/pick_step.js),
  [clipboard.js](../../tools/viewer/web/clipboard.js), [index.html](../../tools/viewer/web/index.html).
- A picked landing zone, in either view, draws the tile grid: the tiles its six soldiers stand on filled, the grid
  round them and its evac zone on its ground's level, following the gizmo as it drags. The tile note says how many
  tiles the squad stands on and the level. A soldier's tile is counted from the game's tile corner, as the compiler's
  zone check counts it. The panel's "over no floor" note counted from the level volume's corner, one tile off across
  and along for a soldier standing on a tile's corner; it now counts from the game's corner too.
  [zones_wiring.js](../../tools/viewer/web/zones_wiring.js) `zoneFootprint`, `soldierTile`,
  [cutaway.js](../../tools/viewer/web/cutaway.js) `updateTileGrid`.
- The guide's Views list, Normal view's switches, View options and landing zones sections and its key table say it
  ([guide.html](../../tools/release/guide/guide.html)). The test hooks gain `normalZones` and `setNormalZones`
  ([viewer_api_names.json](../../tools/viewer/tests/viewer_api_names.json)).

Checked: [browser_smoke.py](../../tools/viewer/tests/browser_smoke.py)'s clear-map check (the switch off hides the
zones and a click goes to the piece; on, a click on the number picks the zone in the normal view with its gizmo and
panel; the grid's filled tiles are the tiles under the drawn soldier points; Escape and the Lights view let it go),
with step-pick, step-views, carried-copy, same-controls, rail-lists (the Views list, one row longer, still fits a short
window), grid-panel and api-names, on test servers. In the editor on a test server: the tutorial's zone and Bar's
first zone picked in the normal view by their number and by a soldier point (the tutorial's under a puddle), turned
by `]` with the grid following, a click in the evac zone picking the street, the switch's state remembered. Node and
repo suites, the guide's tests.

Known gaps: the guide's Views list picture still shows the Normal view's four switches and View options' picture its
Landing zones row; the next guide update retakes them.
