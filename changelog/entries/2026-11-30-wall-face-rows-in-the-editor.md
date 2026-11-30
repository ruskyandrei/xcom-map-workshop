### Each face of a made wall picks any side of any look, from a row of its own

The Wall section's Look row and Faces row of pictures give way to a row for each face: its swatch, its look's name,
its face's materials, **Match** and **Choose…**. Choose… opens the look picker in face mode: every side of every look
a card of its own (685 cards; a look whose two sides draw alike once), the face B cards drawn with the sample turned
round, the wall's own face first and ringed, a side the wall is too thin for greyed out with how thick it must be.
Face 1's look is the wall's own (its ends, top and broken edges), so a new one makes the wall again in it, face 2
keeping what it showed; face 2's is set on the wall as it is. Match gives a face the other side of the look the other
face shows, so a wall looks like the game's own wall again in one click. Pointing at a row outlines its face in the
view, a faint fill over it. Pick from the view (I) in face mode takes the side of the wall clicked that faces the
camera. A face of another map's look says so in its row's tooltip. The Room section's walls row becomes Inside and
Outside (a drawn room's walls go round it anticlockwise, so face 1 is always inside), each setting every wall in one
undo step. Plain stays, for the whole wall (it takes the faces back too). The wall is drawn in both looks'
materials, the other look's donor read when the project opens, when a face is set, or when a pasted or placed wall
needs it.

- [tools/viewer/web/wall_faces.js](../../tools/viewer/web/wall_faces.js) (new): what each face shows, the tidy
  spelling, a face set, face 1's look set with face 2 kept, the matching face, the other looks' slots, the thickness a
  face asks for, a face's words; [walls.js](../../tools/viewer/web/walls.js) loses the Faces row's helpers and binds a
  wall's faces of other looks to their donors' materials (`facedMaterials`).
- [made_panel.js](../../tools/viewer/web/made_panel.js): the face rows (`faceRows`), their buttons, the room's;
  [index.html](../../tools/viewer/web/index.html), [style.css](../../tools/viewer/web/style.css).
- [look_picker.js](../../tools/viewer/web/look_picker.js): face mode (`faceItems`, `cardKey`, a face B card's
  picture key); [made_looks_wiring.js](../../tools/viewer/web/made_looks_wiring.js): the picker opened for a face,
  the turned sample, `setWallFace`, `matchFace`, the faces' donors read (`faceTemplate`, `loadFaceTemplates`,
  `wantFaceTemplate`), the eyedropper's side (`pickedSide`, the catalogue's donor frame now in the page's listing:
  [looks.py](../../tools/bake/looks.py)).
- [made_free.js](../../tools/viewer/web/made_free.js), [made_handles.js](../../tools/viewer/web/made_handles.js),
  [scene_pieces.js](../../tools/viewer/web/scene_pieces.js), [editor_state.js](../../tools/viewer/web/editor_state.js):
  the sections and materials with faces of other looks, redrawn when they change.
- [made_mapping.js](../../tools/viewer/web/made_mapping.js) reads each face as the look it shows (`faceSurface`);
  [made_mapping_wiring.js](../../tools/viewer/web/made_mapping_wiring.js) draws the pointed-at face (`showFace`) and
  puts the Texture mapping fold after the Look row.
- Tests: [wall_faces_test.mjs](../../tools/viewer/tests/wall_faces_test.mjs) (new),
  [walls_test.mjs](../../tools/viewer/tests/walls_test.mjs), [made_mapping_test.mjs](../../tools/viewer/tests/made_mapping_test.mjs);
  the browser check `wall-faces` rewritten ([browser_walls.py](../../tools/viewer/tests/browser_walls.py): the rows,
  the picker in face mode with its greyed cards, a face of another map's look and its materials, Match, face 1's look
  with face 2 kept, face 1's Match, undo, Pick from the view, a plain wall, a room's Inside and Outside);
  [browser_looks.py](../../tools/viewer/tests/browser_looks.py) opens a wall in a look's picker from face 1;
  [test_looks.py](../../tools/bake/tests/test_looks.py); the test hooks' names.
- Known bug added: KB-51 ([F-283](../../research/findings-register.md)), the ice cream shop's floor-tile material
  drawn black in the editor (seen while checking these rows; the faces draw as the look does).
- Checked: the node, viewer and repo suites; the looks and wall-faces tests; the browser checks wall-faces, walls,
  looks, room-buttons, light-bar, free-handles, texture-mapping, floor-listing (police station) and made-prefab,
  modals, reset-all, draw-errors, look-undo, failed-reads, made-break, made-openings, rock-corner, select-kind,
  api-names (URB_Bar); the rows, the picker and the outline looked at on a test server. The guide comes with the game
  check.
