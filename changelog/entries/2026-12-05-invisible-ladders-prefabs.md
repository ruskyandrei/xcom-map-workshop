### Invisible ladders in prefabs, the prefab builder and the copy carried to another map

The fourth stage of the invisible ladder plan: an invisible ladder goes into a prefab and comes out of it as it went
in. A prefab keeps it as a project keeps it, a record of the ladder recipe with its animation and height
(`{actor, template: {kind: 'ladder', version}, ladder: {type, height}, location, rotation}`, prefab schema 9).

- Saved: [prefab_place.js](../../tools/viewer/web/prefab_place.js) `prefabRecords` writes it through
  [piece_records.js](../../tools/viewer/web/piece_records.js) (form `ladder`), and `prefabClip` reads it back into an
  invisible ladder (cover_wiring.js `ladderOf`). A record of a recipe version this editor doesn't make is left out and
  named.
- Checked by the prefab store: [prefabs.py](../../tools/viewer/prefabs.py) takes its five fields and no others, an
  animation of the compiler's (`ladder_edits.LADDER_TYPES`) and a height over 0 up to the compiler's most
  (`LADDER_MAX`). Its size in the prefab's size line is the box the Build makes for it
  ([prefab_bounds.py](../../tools/viewer/prefab_bounds.py), `hidden_ladders.mesh_box`).
- Placed, it keeps its animation and height. A placed prefab mirrored (Alt+X, or a mirrored copy by Shift+Alt+X)
  carries each ladder to the mirrored place and facing, as Mirror does a ladder on a map. The prefab builder draws it,
  picks it with its section and edits it as a map does.
- The copy carried to another map or prefab brings it along, since that copy is made of the same records.
- The prefab test's stage ([prefab_stage.py](../../tools/editor/prefab_stage.py)) carries the record whole into the
  test project. It knows the ladder recipe's versions (`ladder_edits.LADDER_RECIPES`). It warns when a ladder's foot
  is outside the stage's tile grid, where it climbs nowhere, as it warns for a cover block.
- Three browser checks had gone stale: `made-prefab` and `library-flares` still asked for prefab schema 8, and the
  prefab builder's check listed the Invisible kind without the ladder. All three are brought up to date
  ([browser_editing.py](../../tools/viewer/tests/browser_editing.py),
  [browser_smoke.py](../../tools/viewer/tests/browser_smoke.py),
  [browser_builder.py](../../tools/viewer/tests/browser_builder.py)). `ladders` and `ladder-prefab` are in `--all`'s
  editing run.

Checked:
- The viewer suite's prefab tests: a ladder piece kept, listed and measured; fourteen malformed ones refused
  ([test_prefabs.py](../../tools/viewer/tests/test_prefabs.py)).
- The editor's prefab stage tests: a ladder reaching the test project, a newer recipe left out and named, the grid
  warning ([test_prefab_stage.py](../../tools/editor/tests/test_prefab_stage.py)).
- The node, repo and viewer suites.
- On a test server, headless, the new browser check `ladder-prefab`
  ([browser_ladders.py](../../tools/viewer/tests/browser_ladders.py)):
  - two ladders on URB_Bar saved as a prefab and read back as two ladder records;
  - placed again as they were, each where it was against the other;
  - a mirrored copy of the placed prefab at the mirrored places and facings;
  - the prefab builder picking one, its section, an animation change and its undo;
  - one copied on the Bar placed on the Police Station by Ctrl+V.
- `ladders`, `made-prefab`, `builder` and `prefab-test` again.

Known gaps:
- `--all` still refuses to start, because other checks are in none of its runs (`mirror`, `size-tool`, `editor-log`
  and others). That predates this stage.
- `library-flares` was not run again: it needs a test server with a scratch settings file. Its change is only the
  schema number.
- The game check (L5) and the guide (L6) follow.
