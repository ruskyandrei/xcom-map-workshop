### A van's grey building boxes go with the van; a cleared map draws none

A van's own building, drawn as grey boxes to be read, stayed where the van stood when the van was deleted or moved,
and every grey building stayed drawn after Clear map's Pieces part (Discord B15). The Build already takes a deleted
van's building out, clones a moved van's at its new place and takes every building of a cleared map; the view drew
the export as it was, reading neither the pieces nor the cleared mark.

- **Changed:**
  - [floors.js](../../tools/viewer/web/floors.js) `vanBuildingFate(listed, deleted, moved)`: the page's twin of
    `piece_flags.van_building`'s half rule, on a case file both sides read,
    [van_building_cases.json](../../tools/viewer/tests/van_building_cases.json): gone when more than half of what the
    building lists is deleted or moved, carried with its van when more than half moved.
  - [buildings_wiring.js](../../tools/viewer/web/buildings_wiring.js) `fixedBuildings()`: the map's fixed buildings as
    the Build will have them (none on a cleared map; a van's left out or carried by its first moved part's move).
    The grey boxes (`drawOwnVolumes`), the floors code's buildings (`allBuildings`: a moved van's boxes carried) and
    the panel's count read it; the read-only panel says "(moved with it)". The edit run draws them again when it
    changes, so the boxes follow the van as it is dragged; the edit hub's `cleared` run gains `buildings`
    ([edit_hub.js](../../tools/viewer/web/edit_hub.js)), so a clear, its undo and Reset all redraw them.
  - The test hook `viewer.ownBoxes()` ([test_api.js](../../tools/viewer/web/test_api.js)) says which boxes are a
    van's and which moved.
  - The guide's Buildings view legend says a van's boxes follow it and a cleared map has none.
- **Checked:** `node` ([map_buildings_test.mjs](../../tools/viewer/tests/map_buildings_test.mjs), `edit_hub_test.mjs`);
  `viewer` ([test_piece_flags.py](../../tools/viewer/tests/test_piece_flags.py): the shared cases); the browser's
  `map-buildings` check ([browser_smoke.py](../../tools/viewer/tests/browser_smoke.py) `check_van_buildings`, on the
  Bar): a van deleted, its boxes gone and the building out of the floors code; moved two tiles, its boxes two tiles
  on and its carried floor boxes in the floors code; the pieces cleared, no grey box; each undone. `clear-map` still
  passes.
- **Known gaps:** a copied van's building, which the Build clones at the copy's place, has no box drawn for it (it
  needs the copy's link back to its original's building).
