### Sized and mirrored pieces on the page: drawn, moved, saved and read back

Stage Z1's page side of the size tool plan: the editor holds a piece's size (`sizeBy`, project schema 14) and keeps it
through every edit, with no tool yet to set it (the Mirror command and the Size tool come next).

- A piece's size is held beside its matrix, never read back from it: a source's matrix carries the size it was made at
  (`source.sizeBy`: a copy's from its record, none for the map's own pieces) and each root the size it has now
  (`userData.sizeBy`). The pose readers divide the size out first, so a pose stays a rotation whatever the size or
  mirror: [gizmo.js](../../tools/viewer/web/gizmo.js) `sizeMatrix`, `unsizedActor`, `placedPose`, `sizedMatrix` and
  `movedMatrix` (moved there from scene_pieces.js, which hands it on), the gizmo's own actor matrix, and
  [scene_pieces.js](../../tools/viewer/web/scene_pieces.js) `actorPose` (a piece only moved or sized keeps its
  source's rotator exactly). Move, Rotate, Align, a typed pose and the quarter turn move a sized piece rigidly and keep
  its size.
- The gizmo's `applyMatrices` takes sizes with the matrices, and `transform` makes new matrices and sizes one undo step
  (what the Mirror command and the Size tool will use). Reset pose and Reset piece put a piece back where the map has
  it at the size it has (`homeMatrix`); Reset all puts the map's pieces back at their own size too
  ([delete_reset.js](../../tools/viewer/web/delete_reset.js)).
- Saved and read: an added piece's size is part of its state, written and read only by
  [piece_records.js](../../tools/viewer/web/piece_records.js) (`pieceState`, `stateOfRoot`, `stateOf`,
  `recordFields`, `PIECE_FIELDS`; a key only where it is not 1 on each axis, tidied to 1/1,000,000 by project.js
  `sizeOrNull`, never on a made piece), so the clipboard, a copy dragged off, recovery, groups and prefabs carry it. A
  map's own piece sized where it stands is saved as an override with its size and no pose
  ([document_state.js](../../tools/viewer/web/document_state.js)), and read back to its size. The places that read a
  pose from a piece's matrix pass its size: [align.js](../../tools/viewer/web/align.js),
  [builder_session.js](../../tools/viewer/web/builder_session.js), [clipboard.js](../../tools/viewer/web/clipboard.js)
  (a paste, and the Add panel's live source), [floor_listings.js](../../tools/viewer/web/floor_listings.js) (the
  original's box carried with the size, `movedBox`), [prefab_place.js](../../tools/viewer/web/prefab_place.js) and
  [selection.js](../../tools/viewer/web/selection.js).
- A mirrored piece is drawn turned over by three.js as the game's own mirrored pieces already are, and a click picks it
  by its near face (the ray test culls in the mesh's own frame, where a reflection keeps a face's outward side).
- Test hooks `sizeOf`, `sizePiece` (a size given about the pivot, one undo step) and `hitsAt` (every piece under a
  point, nearest first) in [test_api.js](../../tools/viewer/web/test_api.js), named in viewer_api_names.json.

Checked: the new browser check `sized-pieces` ([browser_size.py](../../tools/viewer/tests/browser_size.py)) on the Bar
(a turned prop sized [1.5, 2, 0.5] keeps its pose and records its size alone; moved, both; mirrored, its determinant
turns negative and the first hit under its middle is nearer than its middle; copied, the copy's record and box; the
state applied again writes the same; Reset pose keeps the size; back to 1 leaves no override; undo), with the
api-names, typed-pose, copy-drag, align and reset-all checks on a test server; piece_records_test.mjs and
project_flags_test.mjs cases; the node, viewer and repo suites. Not yet: the compiler and the Build (built in their own
step), and the tools that set a size.
