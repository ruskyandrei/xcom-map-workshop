### A made wall's Faces row: which side of its look each face shows (wall sides, stage A: the editor)

The Wall section of the piece panel has a **Faces** row under the Look row: Two-sided (each face its own side of the
look, as the game's wall has it), or both faces as one side, each choice named after that side's face material
(the ice cream shop's inside wall: Two-sided, Stone Tile Sandstone A B, Wainscoating D). One undo step each; the
wall is drawn again at once. Flip sides still turns the wall, and what each face shows turns with it. A choice the
wall is too thin for is greyed out, saying how thick the wall must be: a side that reaches in past the wall's middle
(the UFO's walls) would cross itself on both faces. The row is hidden on a plain wall, on a wall made elsewhere, and
on a look whose two sides draw alike. The Room section has the same row for all its walls at once.

- [tools/viewer/web/walls.js](../../tools/viewer/web/walls.js): `shownSide`, `tidySides`, `wallSides`,
  `withSides` (the numbers' `sides` in the wall's frame, in their tidy spelling), `faceChoices` and
  `materialWords` (the row's names, titles and greyed choices from the look's catalogue entry), `wallThickness`.
- [tools/viewer/web/made_panel.js](../../tools/viewer/web/made_panel.js),
  [index.html](../../tools/viewer/web/index.html), [style.css](../../tools/viewer/web/style.css): the row in the
  Wall and Room sections (the stylesheet's `.seg`, its names cut short to fit).
- [tools/viewer/web/made_free.js](../../tools/viewer/web/made_free.js): `freeNumbers` spells `sides`, so the mesh's
  key and request carry it; [tools/viewer/generated.py](../../tools/viewer/generated.py) keeps it in the same tidy
  spelling for its cache.
- [tools/viewer/web/made_mapping.js](../../tools/viewer/web/made_mapping.js): the Texture mapping fold's notes, the
  slots whose tiling it reads and the default repeat follow the side each face shows.
- [tools/editor/made_edits.py](../../tools/editor/made_edits.py): `free_valid` takes a wall's `sides`
  (`sides_valid`) and refuses it on a floor or ground shape; the compiler carries it to the Build.
- Fixed on the way, both met by the room's row: a room's Lower and Taller on free-form walls (a room drawn with
  snap off, or one its Faces row made free) wrote `storeys` into numbers that take none, which the compiler refused
  as malformed; now each wall's top goes a storey of its look up or down (`steppedStoreys`, `wallHeightOf`). And an
  undo that took joined walls back to the older form asked the server once for their mesh with the free form's
  leaning ends, which it failed on (an error 500): `madeWallNumbers` sends an older wall's ends as styles only, and
  `wall_numbers` refuses ends of another shape.
- Tests: [walls_test.mjs](../../tools/viewer/tests/walls_test.mjs),
  [made_mapping_test.mjs](../../tools/viewer/tests/made_mapping_test.mjs),
  [made_free_test.mjs](../../tools/viewer/tests/made_free_test.mjs),
  [made_shapes_test.mjs](../../tools/viewer/tests/made_shapes_test.mjs),
  [test_generated.py](../../tools/viewer/tests/test_generated.py),
  [test_compiler_free.py](../../tools/editor/tests/test_compiler_free.py), and the browser check `wall-faces`
  ([browser_walls.py](../../tools/viewer/tests/browser_walls.py), in the police run of
  [browser_smoke.py](../../tools/viewer/tests/browser_smoke.py)).
- Checked: the `node` and `editor` suites; the browser checks `wall-faces`, `walls`, `room-buttons`, `free-handles`
  and `texture-mapping` on a test server. Not played yet.
- Decisions taken with their defaults: the choices named by material; the Room section has the row; the project's
  schema stays as it is (an older release builds such a wall two-sided, without a word).
