### Hides with its building's floor: a piece that collides with nothing hides with the floor it stands in (F-148; project schema 11)

A building floor hides the pieces its list names, and the game editor's rule, which the Build follows, lists only
pieces that collide. A piece that collides with nothing therefore never hides with its floor: the train station's far
gable stays drawn over the hall when the roof hides (F-148). Hiding itself needs no collision (the piece's floor
component does it), and the maps list such pieces themselves. A tick under the Flags group's five rows now lists one.

- **The page**: **Hides with its building's floor**, a row under Blocks walking, Gives cover, Blocks sight, Floor and
  Mouse picks it, in the group's own pattern. It is offered for a piece of a class a floor lists that collides with
  nothing and stands in a building floor's boxes; a piece that collides shows it ticked and greyed (its floor lists it
  anyway), one in no building floor greyed, each with its why. A click is one undo step; Reset all takes it back. It
  is a piece's state (piece_records.js), so a copy, a paste and a prefab carry it, and the editor's cutaway hides the
  piece with its floor as the game will (floor_listings.js).
- **The project** (schema 11): `hidesWithFloor: true` on an override (alone, or with a pose, flags or blasts) or on an
  added copy of a piece. Projects of schema 1 to 10 open as they are and save as 11. A prefab's piece takes the same
  optional field (prefab schema unchanged).
- **The compiler**: one of the map's pieces where it stands goes to a new lane of the native edit, `floorListings`
  ({target, name, box}); a moved or added copy carries `hidesWithFloor` and is made in the map. Notes, no warnings:
  `floor-listing-none` for a piece in no building floor, `floor-listing-collides` for one the rule lists anyway,
  `floor-listing-deleted`, and a value other than true is ignored with a note.
- **The Build**: `buildings.rule(..., forced=True)` skips the collision test for such a piece, in the buildings made
  from nothing and those edited in place (where the map saved no listing of it, the rule's answer). In the map's other
  buildings `native_copy.list_forced` appends its entry (written from its fields) to the floors the rule gives, where
  the building lists it nowhere: one array grows, no volume, tile or light changes, and a project whose only change is
  this builds with its lighting unchanged. The manifest's `nativeCopies.forcedListings` and the light stage say where.
- Where: [flags_panel.js](../../tools/viewer/web/flags_panel.js), [piece_records.js](../../tools/viewer/web/piece_records.js),
  [floor_listings.js](../../tools/viewer/web/floor_listings.js), [document_state.js](../../tools/viewer/web/document_state.js),
  [scene_pieces.js](../../tools/viewer/web/scene_pieces.js), [delete_reset.js](../../tools/viewer/web/delete_reset.js),
  [project.js](../../tools/viewer/web/project.js), [app.js](../../tools/viewer/web/app.js),
  [projects.py](../../tools/viewer/projects.py), [prefabs.py](../../tools/viewer/prefabs.py),
  [compiler.py](../../tools/editor/compiler.py), [floor_edits.py](../../tools/editor/floor_edits.py),
  [native_edit.py](../../tools/editor/native_edit.py), [build.py](../../tools/editor/build.py),
  [buildings.py](../../tools/bake/buildings.py), [native_copy.py](../../tools/bake/native_copy.py);
  [editor-contracts.md](../../research/editor-contracts.md) (section 15 and the record table), the guide's Flags
  section ([guide.html](../../tools/release/guide/guide.html)), [findings-register.md](../../research/findings-register.md)
  (F-148 fixed); [build_outputs.py](../../tools/editor/tests/build_outputs.py) holds the new lane (input police-streams).
- Checked: [test_building_edits.py](../../tools/bake/tests/test_building_edits.py) (URB_PoliceStation's
  `XComLevelActor_170`, no collision, in `XComBuildingVolume_2`'s floor 0: the rule lists it only when forced; listed
  where it stands with nothing else of the building changed and the map's other buildings as they were; listed by an
  edit of that building; a marked copy listed, an unmarked one not); [test_compiler_flags.py](../../tools/editor/tests/test_compiler_flags.py)
  (the lane, the copies' mark, the notes, a malformed value); [test_build.py](../../tools/editor/tests/test_build.py)
  (a project with only a listing builds with the lighting unchanged); the schema in
  [test_projects.py](../../tools/viewer/tests/test_projects.py), [test_prefabs.py](../../tools/viewer/tests/test_prefabs.py),
  [project_flags_test.mjs](../../tools/viewer/tests/project_flags_test.mjs) and
  [piece_records_test.mjs](../../tools/viewer/tests/piece_records_test.mjs); headless on a test server, the browser
  check `floor-listing` ([browser_editing.py](../../tools/viewer/tests/browser_editing.py)): the tick, its record, one
  undo step, the cutaway's listing, a colliding piece ticked and greyed. URB_TrainStation with the far gable ticked,
  built quick, lists `XComLevelActor_201` on the station's top floor beside the near gable.
- Known gaps: the hiding in the game is the coordinator's short hidden run (the first time a Build lists a piece that
  collides with nothing). The camera's cut-out box still passes such a piece by: only the floor hiding is new. The
  tick takes no piece off a floor's list.
