### The EXALT view's capture points and radar arrays drawn as their models, and moved in the Snap setting's steps

A data recovery's encoder and transmitter, and the radar arrays of both EXALT kinds, are drawn as the game shows them
instead of as markers, where the game shows them, and they move in the Snap setting's steps (F-363).

- **The models** ([exalt_models.js](../../tools/viewer/web/exalt_models.js), new, made by
  [spawns_wiring.js](../../tools/viewer/web/spawns_wiring.js)): a capture point of the map's own level is its
  stream's piece, already drawn; one of an added mission is its donor stream's piece from the library (GET
  /library/piece.json); an array, which saves no mesh, is the mesh the game gives it from its content package.
- **The array's mesh** ([library.py](../../tools/viewer/library.py) `content_model`, `CONTENT_MODELS`; GET
  /library/model.json?name=radarArray in [viewer.py](../../tools/viewer/viewer.py)): `ExaltTriArray` read from
  `RadarArrayResources_SF.upk` once, kept in the library's pieces folder as a piece's template is.
- **Where they stand:** a capture point's mesh has its origin at a tile corner and fills the tile beside it, so its
  marker (hidden while its model draws, still what a click near it picks), its gizmo, box select and the camera's
  Find go by the model's middle (`markerAt`; [spawn_selection.js](../../tools/viewer/web/spawn_selection.js)). A
  click on a model picks it.
- **Moves:** a capture point picked alone, and radar arrays, move in the Snap setting's steps (the gizmo's least step
  is no longer a tile for them). A capture point is held so its model's footprint stays inside its hold area
  ([stream_records.js](../../tools/viewer/web/stream_records.js) `heldMove`, now with the Snap steps and the
  footprint), and a hold area's side stops at the model (`holdFace`). The panel's how-to lines and the gizmo's words
  say so.
- **The compiler** ([mission_edits.py](../../tools/editor/mission_edits.py) `CAPTURE_SLACK`): `mission-capture-outside`
  allows a capture point's place 16 units out of its box, since the place is a corner of its mesh.
- The guide's EXALT view section, its mission objects paragraph and its controls table
  ([guide.html](../../tools/release/guide/guide.html)); [ARCHITECTURE.md](../../ARCHITECTURE.md)'s EXALT row names
  the new module.

Checked: [stream_records_test.mjs](../../tools/viewer/tests/stream_records_test.mjs) (a side stopped at a model's
edge; a capture point moved smoothly, held by its footprint, in whole tiles, no room);
[test_library.py](../../tools/viewer/tests/test_library.py) (the array's mesh exported once with its materials and
textures, an unknown name refused); [test_compiler.py](../../tools/editor/tests/test_compiler.py) (a place 10 units
out warns of nothing, 20 does); the `node`, `editor`, `viewer`, `release` and `repo` suites; `browser_smoke.py
--projects --only exalt` on a test server, which now waits for Police Station's transmitter to be drawn as its piece
(its marker in the middle of its tile), holds it by its model at its area's west side with snap off and has the side
stop at the model, draws a Liquor Store array as its model and moves it 30.5 units with snap off, and draws an added
data recovery's capture points on the Bar from the library, their markers in the middle of a tile. On the tester's
URB_SmallCemetery project (a test server with a scratch cache, headless): the encoder and transmitter drawn as their
models, their markers at the models' middles, the encoder moved 37.5 units with snap off and held by its model at its
area's south side, and a click on the model picked it. The guide's EXALT pictures still show markers. Not played in
the game.
