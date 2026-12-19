### The page draws a made piece's named game materials as the Build makes them

The asset library's stage M2, second half, item 4: a made wall, floor, roof or ground shape that names game materials
on its zones is drawn in them, in the map view, the prefab builder, a prefab's card and the placing preview.

- **One lowering for the Build and the page**: the server's `POST /materials/zones.json {generated}` lowers a piece's
  zones as the compile does ([zone_edits.py](../../tools/editor/zone_edits.py) `lowered`, `page_answer`;
  [material_index.py](../../tools/viewer/material_index.py) `zones`; [viewer.py](../../tools/viewer/viewer.py)):
  the slots each named material goes on, a wall face's zones mapped by their slots, a slab's or ground shape's into
  its surfaces, and a row a zone (named, refused, unknown, missing, left, empty, lost). The page draws the materials
  from the index's records (`POST /materials/records.json`) and asks its mesh with the same mappings
  ([made_free.js](../../tools/viewer/web/made_free.js) `freeNumbers`, `zoneKey`, `zoneMaterials`).
- **The wiring** ([made_zone_wiring.js](../../tools/viewer/web/made_zone_wiring.js)): an answer is asked once per
  piece's zones and kept ([editor_state.js](../../tools/viewer/web/editor_state.js) `zoneAnswers`), the pieces drawn
  again when it comes ([scene_pieces.js](../../tools/viewer/web/scene_pieces.js), [made_handles.js](../../tools/viewer/web/made_handles.js),
  whose redraw keeps the look's own materials beside for a zone cleared); a project or prefab opened reads them
  before drawing; a prefab's card and placing read them too ([prefab_place.js](../../tools/viewer/web/prefab_place.js)).
  A material the page cannot draw, or a zone the Build leaves off, shows the look's own: never an error.
- **What a face shows and its zones stay together** ([wall_faces.js](../../tools/viewer/web/wall_faces.js): a face's
  entry's `base`; Choose…, Match and Flip keep a face's zones) and **mirror with it**
  ([made_mirror.js](../../tools/viewer/web/made_mirror.js): across, a face's zones go with what it shows; along, a
  zone's own mapping is mirrored as the faces' is; a slab's top and underside as their surfaces).
- **One read-only line** on the Wall, Floor and Ground sections names the piece's materials and says which are kept
  to the look and why ([made_materials.js](../../tools/viewer/web/made_materials.js) `zoneLine`,
  [made_panel.js](../../tools/viewer/web/made_panel.js), [index.html](../../tools/viewer/web/index.html)). No picker
  and no rows: that is stage M4.
- **The record's rule sets a zone** on both sides alike (`set_zone` and `setZone`, `game_zone`, `zone_keys`,
  `zone_of`; their cases in [made_material_cases.json](../../tools/viewer/tests/made_material_cases.json)), and the
  test hooks `setZoneMaterial(id, zone, path, mapping)` (one undo step) and `zoneMaterialOf(id, zone)`
  ([test_api.js](../../tools/viewer/web/test_api.js), named in
  [viewer_api_names.json](../../tools/viewer/tests/viewer_api_names.json)).

Checked: `run_tests.py node` (with [made_zone_drawing_test.mjs](../../tools/viewer/tests/made_zone_drawing_test.mjs)),
`viewer -k test_made -k test_material -k twin -k api`, `editor -k test_compiler_zones`, `repo`; a headless browser on
a test server with a scratch cache: a project naming a wall's two faces, a band and a trim, a refused material, a
floor's top and a ground shape's top drew each named material in its slots (the refused wall in its look's, its line
saying why), clearing the trim and naming face 2's surface through the hook drew them at once, two undos put them
back, and a zone a wall has not was refused with its reason; no page error.

Known gaps: the Texture mapping fold shows the faces' own mapping, not a zone's; a face row's swatch is its look's.
Both are the picker stage's (M4).

Agent use: the drawing follows the record an agent writes; an agent driving the page reads and sets a zone through
`viewer.zoneMaterialOf` and `viewer.setZoneMaterial`, and `POST /materials/zones.json` answers what the Build will
put on each slot.
