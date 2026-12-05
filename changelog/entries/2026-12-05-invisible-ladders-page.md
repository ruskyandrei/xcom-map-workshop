### Invisible ladders on the page: placed, sized by a handle at the top, three animations

The third stage of the invisible ladder plan: the editor makes and edits the invisible ladders the compiler and the
Build already take. The Add panel's Invisible kind has **Invisible ladder** beside Cover block and Invisible floor.
One from the Add panel goes down at the middle of the tile under the cursor, facing a quarter turn, as the game's own
ladders stand, three storeys tall; after that it moves and turns under Snap like any piece
([clipboard.js](../../tools/viewer/web/clipboard.js) `dropTarget`, the clip's `tileMiddle`).

- In the view it is a thin column up its climb, a spine with a chevron pointing up under each storey's line, a bar at
  its top and an arrow at its foot along its facing, toward the tile it climbs to, in a colour nothing else has. The
  look was picked from a sheet of three (rungs, chevrons, a dashed column): the chevrons say which way the climb goes
  and how many storeys at a glance, with few lines however tall. It is drawn as the cover blocks are, and left out of
  the Map picture.
- Picked, its two end tiles are marked as a real ladder's are (green: floor; red: none), counted with the floors the
  compiler counts ([selection.js](../../tools/viewer/web/selection.js) `ladderNow`, at the height the game reads,
  `pathHeight`). One white handle on a stem at its top sets its height in the Snap setting's steps (smoothly, 24, a
  storey of 64), from one storey up to 2048 units; held under one storey it stops there and the hint says why. The
  rail's Size is dimmed for it with its reason. Mirror moves it to the mirrored place and facing and never sizes it
  ([mirror.js](../../tools/viewer/web/mirror.js), its own kind). It takes the other controls every piece takes: the
  gizmo, `[` and `]`, copy and paste, Shift+drag, Delete, groups, box select and Select all of a kind (every invisible
  ladder is one kind).
- Its section of the piece panel: Animation as three buttons (Ladder, Drain pipe, Alien lift), Height beside its
  storeys, and one sentence of what the game does, such as "Soldiers climb from its foot to the floor at its top here,
  6 storeys." or "No climb: there is no floor at its top." Every change is one undo step.

Where: the pure module [ladder_path.js](../../tools/viewer/web/ladder_path.js) (the record and its limits, the start,
the height's steps, ends, storeys, words, the marker's lines; its test
[ladder_path_test.mjs](../../tools/viewer/tests/ladder_path_test.mjs)); the wiring beside the cover blocks'
([cover_wiring.js](../../tools/viewer/web/cover_wiring.js): its template, its section, its top handle among the
cover handles); its record written and read ([piece_records.js](../../tools/viewer/web/piece_records.js) form
`ladder`, [document_state.js](../../tools/viewer/web/document_state.js), [scene_pieces.js](../../tools/viewer/web/scene_pieces.js))
and checked ([project.js](../../tools/viewer/web/project.js), with schema 15's history line); the section in
[index.html](../../tools/viewer/web/index.html); left out where cover blocks are (flags, floor listings, buildings,
the baked light, This prefab's list, the ground under a floor); [size_tool.js](../../tools/viewer/web/size_tool.js),
[select_kind.js](../../tools/viewer/web/select_kind.js), [edit_hub.js](../../tools/viewer/web/edit_hub.js) (its
sentence kept up after an edit), the test hooks `ladderOf`, `setLadder` and `ladderPanelText`
([test_api.js](../../tools/viewer/web/test_api.js), [viewer_api_names.json](../../tools/viewer/tests/viewer_api_names.json)).
The record's versions, animations and most height are twin constants with the compiler's
([twin_constants.json](../../tools/viewer/tests/twin_constants.json)). ARCHITECTURE.md's cover row and UI-GUIDELINES.md
name it.

Checked: the node suite (the new test, the record's written and read forms, the project's checks of it, the twin
constants), the viewer twin constants test, the page's names (web_names.py: no new finding); on a test server, headless,
the new browser check `ladders` ([browser_ladders.py](../../tools/viewer/tests/browser_ladders.py): placed at a tile's
middle, its section and the dimmed Size, beside URB_Bar's own ladder up the bar's wall it climbs six storeys with both
ends green and a click on its column picks it, its top handle with snap off, at 24 and at 96, held under a storey,
Esc, a typed height, the three animations, a quarter turn, the ring, Mirror X and a mirrored copy, copy and paste,
Select all of a kind, Ctrl+G, Delete and undo, the state read back, red ends off the floor), and `api-names`, `adding`,
`library`, `cover`, `mirror` and `size-tool` again.

Known gaps: the prefab store, the prefab test and a prefab placed are the next stage, so a copy carried to another map
or saved in a prefab leaves an invisible ladder out until then. The game check (L5) and the guide (L6) follow.
