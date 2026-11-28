### A project builds a prop already broken (project schema 12, prefab schema 6)

The broken props plan's stage D2 (S21): a project records a prop built damaged or destroyed, and the compiler hands it
to the Build.

- **The record:** `state: "damaged" | "destroyed"` on an override (no pose needed, as a broken wall's `blasts`) or on an
  added copy: [projects.py](../../tools/viewer/projects.py) schema 12 (1 to 11 read as they are),
  [prefabs.py](../../tools/viewer/prefabs.py) schema 6 (a prefab's copy carries it, checked as one of the two words),
  [prefab_stage.py](../../tools/editor/prefab_stage.py) (a prefab's test takes it). The page writes the new numbers
  and its validators take the field ([project.js](../../tools/viewer/web/project.js) `validOverride`, `validAdded`;
  [prefabs.js](../../tools/viewer/web/prefabs.js)); its control comes with D4. The contract:
  [editor-contracts.md](../../research/editor-contracts.md), section 17.
- **The compiler:** a new family, [state_edits.py](../../tools/editor/state_edits.py) (`StateEdits`), with small hooks
  in [compiler.py](../../tools/editor/compiler.py)'s `overrides`, `override` and `add`. A state builds where the
  piece has a mesh or material look for it (export 52); one it has none for, or whose look is gone (Delete does that),
  is noted (`state-left-out`) and the piece is built whole; a malformed one leaves the record out. One of the map's
  pieces where it stands goes into the new `pieceStates` lane, a moved piece's or a copy's rides on its copy
  (`states` on the spec's copy, `state` on the native edit's): [native_edit.py](../../tools/editor/native_edit.py).
  The notes and warnings of the plan's 2.6 and 2.7: `state-remote-event` (the emptied events fire a remote event),
  `mission-linked` (the map's Kismet names a piece built broken where it stands), `state-patch-events` (a Long War
  patch level adds destruction events to its archetype) and `prop-broken` (what is built). The floor checks count a
  piece built broken where it stands as a change of its tiles, and one with its collision off as giving no floor
  ([floor_edits.py](../../tools/editor/floor_edits.py)).
- [ARCHITECTURE.md](../../ARCHITECTURE.md) lists the family; [structure.json](../../tools/repo/structure.json) holds
  that it never imports the compiler.
- **Checked:** `editor`: [test_compiler_states.py](../../tools/editor/tests/test_compiler_states.py) (a window built
  damaged and a car destroyed where they stand, states with no look, an export before 52, a malformed state, a deleted
  piece, a moved piece's and a copy's state, the warnings and notes, the floors), the malformed cases in
  [test_compiler_malformed.py](../../tools/editor/tests/test_compiler_malformed.py), the schema numbers in
  [test_compiler.py](../../tools/editor/tests/test_compiler.py) and
  [test_compiler_effects.py](../../tools/editor/tests/test_compiler_effects.py); `viewer`:
  [test_projects.py](../../tools/viewer/tests/test_projects.py), [test_prefabs.py](../../tools/viewer/tests/test_prefabs.py)
  and [twin_constants.json](../../tools/viewer/tests/twin_constants.json); `node`: the page's validators in
  [project_flags_test.mjs](../../tools/viewer/tests/project_flags_test.mjs), the schema number in the project tests.
- **Known gaps:** a car's or van's state on the whole assembly (each member by its own events) follows once the car
  parts work (S22) is in; until then a state builds on the piece it is recorded on.
