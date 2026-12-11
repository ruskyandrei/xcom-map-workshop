### The Patches view edits Long War's patch levels: parts moved and deleted, rework areas moved and sized, a level switched off

Part D of the patch levels plan. In the Patches view (Shift+P) the picked Long War level's parts are edited with the
controls every thing takes, each edit one undo step, all of it made in the variant's own copy of the level
(`<level>_<variant>.upk`): the game's file and the other maps that stream the level are never changed.

- **A piece or ladder** of the picked level (a hidden cover block, a hidden ladder) takes the pieces' gizmo: moved and
  turned in the Snap setting's steps, or freely with Snap off; Delete takes it out of this map's copy and Ctrl+Z or
  Reset brings it back. Its chip no longer says "not editable", and its tip says where it is edited. Size is dimmed
  with the reason (a part keeps its own size, decision D7); Mirror, a copy (Ctrl+C, X, V, D, a Shift+drag, Save as
  prefab) and Ctrl+G say in one sentence why not.
  A level's lights are no parts (decision D10).
- **A rework area** picked takes a view gizmo that moves it (R and the brackets say the game reads it unturned) and one
  white handle on a stem out of its top that sizes its reach in Snap's steps, with the panel's Reach field beside it;
  the panel's Delete and Reset. The Build places and scales the level's volume so the battle reads the cube asked for,
  its own proportions and rotation kept.
- **Each level's tick** in the list switches it off for this map: the variant's records stream none of it, its parts,
  script and areas go, and it is drawn in no view (its pieces, lights and spawn points); the project's edits of it are
  kept for when it is on again. **All off** and **All on** in the list's head set and take off Clear map's Long War's
  patch levels part, one home with Clear map's row; with the map's pieces or that part cleared every level is off and
  the ticks are dimmed with the reason.
- **The rules that join them** (the plan's section 4), in the compiler and the page alike: a change of the level's
  script that acts on a deleted part, or chooses by a deleted area, is named in the list, the panel and the Build's
  notes (`patch-needs`); a kept piece that an area covered and none covers any more is warned of with its tiles
  (`patch-area-needed`); a level off leaves its edits out (`patch-off`); the clear wins; the helpers the compiler takes
  out by itself are left alone where the project has a record of its own for them (`patch-helper-kept`). The list
  shows the project's edits of the picked level, each with Reset.
- **The Diagonal cover view** follows the areas as the project has them, so a mark's warning goes when its area is
  moved off it, shrunk, deleted or switched off with its level (KB-22 has the new workaround).

The project's schema is 19: `patches` (`{ <level>: { off?, script?, skip? } }`, `script` and `skip` taken and carried
for Part E) and an override's `area` (`{ centre, radius }`) for a level's rework area.

Where: the page in [patches_wiring.js](../../tools/viewer/web/patches_wiring.js) (ticks, edits, the area's gizmo and
handle, the panel's Reach, Delete and Reset) and [patch_rules.js](../../tools/viewer/web/patch_rules.js)
(`patchEditable`, `levelOff`, `areaAs`, `partsAs`, `needs`, `areaNeeded`, `PATCH_HINTS`), state in
[editor_state.js](../../tools/viewer/web/editor_state.js), records in
[document_state.js](../../tools/viewer/web/document_state.js) and
[document_session.js](../../tools/viewer/web/document_session.js), the schema in
[project.js](../../tools/viewer/web/project.js) and [projects.py](../../tools/viewer/projects.py); the gizmo's `fixed`,
Mirror and the draw loop in [app.js](../../tools/viewer/web/app.js); Delete and Reset all in
[delete_reset.js](../../tools/viewer/web/delete_reset.js); the chip and copies in
[selection.js](../../tools/viewer/web/selection.js) and [clipboard.js](../../tools/viewer/web/clipboard.js); Size in
[size_tool.js](../../tools/viewer/web/size_tool.js); Save as prefab in
[prefab_place.js](../../tools/viewer/web/prefab_place.js); the edit count in
[piece_status.js](../../tools/viewer/web/piece_status.js); a level off drawn in no view in
[cutaway.js](../../tools/viewer/web/cutaway.js), [lights_wiring.js](../../tools/viewer/web/lights_wiring.js),
[spawns_view.js](../../tools/viewer/web/spawns_view.js) and [spawns_wiring.js](../../tools/viewer/web/spawns_wiring.js)
(the spawn points join the edit hub's cleared run, [edit_hub.js](../../tools/viewer/web/edit_hub.js)); the diagonal
marks in [diagonal_marks.js](../../tools/viewer/web/diagonal_marks.js) and
[diagonal_wiring.js](../../tools/viewer/web/diagonal_wiring.js); [index.html](../../tools/viewer/web/index.html) and
[style.css](../../tools/viewer/web/style.css). The compiler's family [patch_edits.py](../../tools/editor/patch_edits.py)
(joined in [compiler.py](../../tools/editor/compiler.py), [native_edit.py](../../tools/editor/native_edit.py)'s lanes
`streamAreas`, `streamScripts`, `dropStreams`, [diagonal_edits.py](../../tools/editor/diagonal_edits.py),
[structure.json](../../tools/repo/structure.json)); the copy tool's `--areas` and a deleted hidden part's tile box in
[stream_copy.py](../../tools/bake/stream_copy.py); the Build's lanes, the records' `dropStreams` and the manifest's in
[build.py](../../tools/editor/build.py), read beside `dropPatches` by every install path through
[mapsini.py](../../tools/viewer/mapsini.py) `drop_for` ([installs.py](../../tools/viewer/installs.py),
[manager.py](../../tools/viewer/manager.py), [lab_install.py](../../tools/lab/lab_install.py),
[deploy_fixture.py](../../tools/bake/deploy_fixture.py)). The contract's section 4 rows and a new section 22
([editor-contracts.md](../../research/editor-contracts.md)); [ARCHITECTURE.md](../../ARCHITECTURE.md)'s rows.

Checked by [patch_rules_test.mjs](../../tools/viewer/tests/patch_rules_test.mjs) (levels off, what the gizmo takes, an
area as the project has it, the cubes the battle reworks, rules 1 to 3, the hints),
[project_patches_test.mjs](../../tools/viewer/tests/project_patches_test.mjs) and
[test_projects.py](../../tools/viewer/tests/test_projects.py) on the shared cases
[project_patches_cases.json](../../tools/viewer/tests/project_patches_cases.json),
[diagonal_marks_test.mjs](../../tools/viewer/tests/diagonal_marks_test.mjs) (an area moved, sized, deleted, its level
off), [spawns_view_test.mjs](../../tools/viewer/tests/spawns_view_test.mjs) (a level off shows none of its spawn points), [test_compiler_patches.py](../../tools/editor/tests/test_compiler_patches.py) (a block moved and deleted, an
area placed, sized and deleted, rules 1 to 7, the errors in a patch's words, a mission level as before, the diagonal
marks), [test_stream_copy.py](../../tools/bake/tests/test_stream_copy.py) on a copy of `patch_bar` read from the LWR v3
lab copy (an area sized reads back its reach and its brush box; a block and a ladder moved keep every script
reference; a deleted block's tile box), [test_build.py](../../tools/editor/tests/test_build.py) (a level off streamed by
no record, no slot left empty; a block moved and an area sized shipped in the level's copy),
[test_mapsini.py](../../tools/viewer/tests/test_mapsini.py), [test_play.py](../../tools/viewer/tests/test_play.py),
[test_play_names.py](../../tools/viewer/tests/test_play_names.py) and [test_deploy.py](../../tools/bake/tests/test_deploy.py)
(`dropStreams` beside `dropPatches`), the browser check `patches` grown
([browser_patches.py](../../tools/viewer/tests/browser_patches.py): a block dragged with Snap off and on, deleted and
undone; an area's handle, arrow, Reach and Delete; a level unticked hiding its parts; All off; saved and reopened, the
same state), the browser checks `diagonal`, `step-views`, `same-controls` and `exalt`, and the node, viewer, editor,
bake and repo suites.

Known gaps:

- A change that goes with a deleted part or area (rules 1 and 2) is handed on as a skip (`streamScripts`) and named in
  the notes, but the Build leaves its steps in the level's copy until Part E cuts them out: there they find nothing to
  act on, and the game logs a script warning as the level loads (as EXP-132 saw for an op naming an actor the copy
  does not spawn). The page and the compiler take the project's `script` and `skip` and carry them; nothing switches
  them yet.
- Rule 3 is checked for the level's own kept pieces; a change's targets are counted against the areas on the page
  (rule 9) but not warned of by the compiler.
- An export older than the install's level is not found out as the page opens: the Build warns when the file it
  copies is not the one the export read (`streams[<level>].sha256`).
- The build outputs' record ([build_outputs.py](../../tools/editor/tests/build_outputs.py)) has no input of its own
  that makes the new lanes, and its `LANES` does not list them, as it lists none of the EXALT levels' lanes.
- No game run in this part: the edits' play in the game is Part F's.
