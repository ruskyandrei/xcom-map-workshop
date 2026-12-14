### Map maker: a project the user already has (fetch, diff, patch, publish, put)

The map maker's commands for work that reaches the user's editor, and for changing a project the user has edited
without losing their edits:

- [project_patch.py](../../tools/mapmaking/project_patch.py): `fetch` (reads a project, its picture and whether a
  draft is open from the user's editor; keeps it as the map's baseline and places a working copy in the workspace),
  `diff` (two documents, runs or baselines, the server's own keys apart), `upgrade` (the page opens and saves an
  older schema), `publish` (a new project in the user's editor), `put` (a changed copy back at the revision it was
  fetched at), `prefab import`, and `patch pair-cover | faces | move | delete-base | merge-buildings | to-grid |
  carry-edits`. Only fetch, publish, put and prefab import talk to the user's editor; they read only unless given
  `--apply`, refuse the workspace's own server, another game's editor, another program and any address off this
  computer, and stop on a revision that moved, an unsaved draft or a name clash. A publish cut short leaves a
  record the next run recovers from, so exactly one write reaches the editor.
- [patch_ops.py](../../tools/mapmaking/patch_ops.py): the document operations behind them, pure, each one doing
  nothing where an earlier run already did it.
- Tests: [test_patch_ops.py](../../tools/mapmaking/tests/test_patch_ops.py),
  [test_project_patch.py](../../tools/mapmaking/tests/test_project_patch.py) on two real editor servers over a made-up
  game and a proxy that loses answers and fails uploads.

Checked: the tests above (27), among them a piece moved off the grid by hand and a changed mission that survive an
unrelated patch and a put, with and without a save made in between.

Known gaps: `upgrade` has not run with the real page in a test (the page step is a stand-in there). `patch faces`
sets which side of a wall's own look a face shows, on free-form walls only. `patch pair-cover` pairs what it is
given and does not find the piece a block stands on. `patch to-grid` aligns pivots, not boxes.
