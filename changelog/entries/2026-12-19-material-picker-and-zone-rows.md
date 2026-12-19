### The material picker: a Materials side, zone rows on made pieces, the eyedropper and a zone's own mapping

Asset library stage M4: game materials are picked for a made piece's zones in the page.

- **The look picker has two sides**, Looks and Materials ([look_picker.js](../../tools/viewer/web/look_picker.js),
  [material_picker.js](../../tools/viewer/web/material_picker.js)), switched in its head as the Open window's sides
  are, the side last used remembered. The Materials side lists the game's materials the Build keeps on the kind of
  piece (`POST /materials/offer.json`), by kind with the project's own first, each group one row until "All ›";
  All, Game and Mine (Mine says that materials made from pictures are not in the library yet), Tiles only,
  Favourites only (kept in this browser), the setting and the find box; "Show them" lists those that can't go there,
  each with why. A card shows its colour texture's swatch at once and then a sample drawn in the page's Game look (a
  wall panel, or a patch for floors and ground), the cards in view first, kept by the server; its tooltip and the
  status line give where it comes from, its repeat, what it shows broken and what it adds to a map.
- **Zone rows** ([zone_rows_wiring.js](../../tools/viewer/web/zone_rows_wiring.js), in
  [made_panel.js](../../tools/viewer/web/made_panel.js)'s sections, laid in [index.html](../../tools/viewer/web/index.html)
  and [style.css](../../tools/viewer/web/style.css)): a wall's face Choose… gives a look (Looks side: the face's look
  whole, its surface and band its look's own again) or a material for its surface alone (Materials side); a Band row
  under a face whose look has one ("with the surface" while its face's surface takes it); one Trims row a wall; a Body
  fold with what a break shows and its fragments, as the look gives them, not settable yet; a floor's "Top and edges"
  with its underside under a fold; a ground shape's "Top and sides"; a room's inside and outside rows take a material
  for all its walls. Each choice and each reset icon is one undo step on the piece and the pieces a look change takes,
  drawn in it at once. A row's line repeats the compiler's words where the Build does otherwise. The read-only
  materials line is gone.
- **The Texture mapping fold maps a picked zone** ([made_mapping_wiring.js](../../tools/viewer/web/made_mapping_wiring.js)):
  a row clicked is picked; the fold then shows and sets that zone's own mapping, its handles in the view under Snap,
  a drag drawn at once from the answer the piece had. A new mode, Along ([made_mapping.js](../../tools/viewer/web/made_mapping.js)
  `withMode`), is size along the surface and fit once up it.
- **The eyedropper**: I with a row picked (or the picker's Pick from the view) takes the material of the section
  clicked on any piece in the view, judged for the kind of piece by the server; one that can't go there leaves the
  zone as it was and the hint line says why; Shift+click on a face's takes the wall's whole look
  ([made_looks_wiring.js](../../tools/viewer/web/made_looks_wiring.js), [navigation.js](../../tools/viewer/web/navigation.js),
  [pointer_wiring.js](../../tools/viewer/web/pointer_wiring.js)). Plain I was free outside wall drawing; Shift+I stays
  the asset view's Tiles view.
- Test hooks `zoneRowsState`, `zoneActive`, `pickerSide` ([test_api.js](../../tools/viewer/web/test_api.js),
  [viewer_api_names.json](../../tools/viewer/tests/viewer_api_names.json)); contracts 25a's page part rewritten
  ([editor-contracts.md](../../research/editor-contracts.md)); [ARCHITECTURE.md](../../ARCHITECTURE.md) rows.

Checked: the new browser checks `material-pick` and `material-builder`
([browser_material_pick.py](../../tools/viewer/tests/browser_material_pick.py), registered in
[browser_smoke.py](../../tools/viewer/tests/browser_smoke.py) as the `materials` run of `--all`, whose server is given the
settings' game install, read only, and whose scratch cache now has the game's material index scanned): a wall's rows,
face 1's two sides, the Materials side's groups, Mine's line and a sample drawn, a card chosen and drawn in its slots in
one undo step, undone, redone and reset, a band and the trims on the Materials side alone, a floor's and a ground
shape's top, the eyedropper on a game piece whose material is offered and on one refused (the hint gives the fitness
rule's reason, nothing changes), Mirror keeping the zones, the wall's parts and bounds unchanged by a material; a wall
in the prefab builder given a material from its face row. `made_mapping_test.mjs` (Along), the node suite (92 files).

For agents: nothing new to call; an agent names the same zones with `mapmaker` (`materials=` on a wall, slab or ground,
the change list's `material` operation) and lists what a kind of piece takes with `mapmaker looks material --on`;
the page's rows show what an agent named, with the compiler's words.

Known gaps: KB-142 (a zone's handles stand on the whole face; F-760). The list's speed: F-761.
