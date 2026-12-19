### A made wall's face shows a Trims line, and its Body fold a Fragments choice

The piece panel sets what stage M3b's records hold. Each face of a made wall shows a Trims line under its rows: As the
look, None and Choose… ([zone_rows_wiring.js](../../tools/viewer/web/zone_rows_wiring.js) `trimsRowOf`, its rules in
the new pure [wall_body.js](../../tools/viewer/web/wall_body.js)). None takes the face's trims off and the material
named on them with it; Choose… opens the look picker titled "Trims for face N", its Looks side giving the face another
look's side for its trims (a side of the wall's own look kept as its letter) and its Materials side a material on that
face's trims alone, which the line names with its reset. The wall's one Top and trims row (every trim and cap slot no
face's trims name) moved into the Body fold beside Inside, and the fold holds the Fragments choice: As the look,
Smaller, Larger, its words saying what a break then makes ([index.html](../../tools/viewer/web/index.html),
[style.css](../../tools/viewer/web/style.css), [zone_rows.js](../../tools/viewer/web/zone_rows.js) `ZONE_ROWS`).

- **One way, one rule:** each choice is one undo step on the piece and the pieces a look change takes, through
  `changeWallFaces` ([made_looks_wiring.js](../../tools/viewer/web/made_looks_wiring.js), [app.js](../../tools/viewer/web/app.js));
  the mesh drawn is the server's for the new numbers (made_free.js sends `trims` and `fragments`), so the page has no
  rule of its own. Save, copy and paste, Mirror and Select all of a kind keep it with the record. Mirror across a wall's
  thickness is a mirror along it and a half turn, so the record's faces keep their trims and look the other way; across
  without the turn, each face takes the other's trims.
- **Words:** the zone words that said a slot of a wall's own caps, ends, a floor's edges or a ground shape's sides waited
  for a later stage say what they draw in now ([made_materials.py](../../tools/viewer/made_materials.py) `LATER_WORDS`,
  [zone_edits.py](../../tools/editor/zone_edits.py) the `zone-shared` note, [made_zones.py](../../tools/bake/made_zones.py)).
- **Documents:** the contracts' "A face's Trims line and the Body fold"
  ([editor-contracts.md](../../research/editor-contracts.md)), [ARCHITECTURE.md](../../ARCHITECTURE.md)'s rows for
  the zone rows.
- **Checked:** the new browser check `wall-body` in the `materials` run
  ([browser_wall_body.py](../../tools/viewer/tests/browser_wall_body.py),
  [browser_smoke.py](../../tools/viewer/tests/browser_smoke.py)), on the Bar with the install read: None drawn at once
  (the wall 4 thinner on that face), undone and redone; Choose… on face 2 taking another look's side, then a material
  on its trims alone and its reset; As the look; Smaller, Larger and As the look each one undo step; copy and paste
  keeping both; Mirror turning the wall a half turn with its faces' trims kept; Select all of a kind picking three walls
  and Larger setting them all in one step; a room's face row giving its four walls a material in one step. The
  `materials` run passed (3 checks). Node tests [wall_body_test.mjs](../../tools/viewer/tests/wall_body_test.mjs),
  [material_side_test.mjs](../../tools/viewer/tests/material_side_test.mjs), the twin constants' `wallFragments`
  ([twin_constants.json](../../tools/viewer/tests/twin_constants.json)), and two mirror cases of a wall with its
  faces' trims (one another look's, one none) and its fragments, across with and without the half turn, which
  [test_made_mirror.py](../../tools/viewer/tests/test_made_mirror.py) builds and finds mirrored slot by slot
  ([made_mirror_cases.json](../../tools/viewer/tests/made_mirror_cases.json)).
- **Known gaps:** Match keeps a face's trims as they were (a face matched to another keeps the trims it named), and a
  trims letter names a side of the wall's own look, so a face whose wall then takes another look reads that look's
  side.
- **Agent use:** the page's test hooks `zoneRowsState()` (rows' `trims` and `line`) and `fragmentsState()`
  ([test_api.js](../../tools/viewer/web/test_api.js); the `api-names` check's lists name `fragmentsState`:
  [viewer_api_names.json](../../tools/viewer/tests/viewer_api_names.json)); an agent sets the same records through the
  map maker (its own entry).
