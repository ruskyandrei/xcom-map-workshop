### Two picked diagonal cover marks can change tiles under Mirror

Review finding 7 of the size tool review: Mirror moved the picked marks one at a time, and each move waited for its
tile to be free. Two marks side by side, mirrored across the tile line between them, each land on the other's tile.
Neither tile ever came free, so Mirror said a mark would land on another, though the result has one mark a tile.

- [diagonal_marks.js](../../tools/viewer/web/diagonal_marks.js) `moveMarks` moves marks together, each with the
  corners and half corners it has where it lands. A mark may land where another of them stood. It refuses where a
  mark that stays holds the tile, where two marks go to one tile, or where a tile has no mark. Each lands as
  `moveMark` and `setCorners` make it: a map's mark home again with its own corners is the map's own again, and one
  that followed its piece becomes the project's own.
- [diagonal_wiring.js](../../tools/viewer/web/diagonal_wiring.js) `mirrorPicked` uses it, so the corners (full and
  half) are mirrored in the same step. The refusal now says that the tile has a mark that is not picked. The view
  gives the browser checks a hook, `pickMarks`, that picks the marks on given tiles as clicks do
  ([test_api.js](../../tools/viewer/web/test_api.js), [app.js](../../tools/viewer/web/app.js),
  [viewer_api_names.json](../../tools/viewer/tests/viewer_api_names.json)).
- Checked with the node test [diagonal_marks_test.mjs](../../tools/viewer/tests/diagonal_marks_test.mjs). The map's
  full mark and half mark change tiles that one move at a time can't, each keeping its height and its home, and
  mirrored again they are the map's own. A project's mark and a map's mark change tiles too. The refusals are covered,
  a mark staying on its own tile takes its new corners, and a carried mark moved by hand follows its piece no more.
- Checked with a new browser check, `mirror-tiles` ([browser_size.py](../../tools/viewer/tests/browser_size.py)
  `check_mirror_tiles`, a row of [browser_smoke.py](../../tools/viewer/tests/browser_smoke.py)'s table). Two of the
  project's marks side by side on the Bar, a full one and a half one, are mirrored by Alt+X. They change tiles with
  mirrored corners in one undo step, both stay picked, and undo puts them back. The check failed on the code before the
  fix with the old refusal, and it passes after.
