### The EXALT cleanup's edges held by shared cases, and its choices that name nothing

What the merge review of the EXALT cleanup found thin, after its two fixes (Keep dressing and the gas station's pods,
the compile's note):

- **Shared cases for the edges** ([exalt_cleanup_cases.json](../../tools/viewer/tests/exalt_cleanup_cases.json), a third
  set read by [test_exalt_cleanup.py](../../tools/bake/tests/test_exalt_cleanup.py) and
  [exalt_cleanup_test.mjs](../../tools/viewer/tests/exalt_cleanup_test.mjs)): two pods, vapour at the reach (192
  units: it follows) and one unit past it (it never changes), a pod chosen Keep (its vapour stays with it), a pod
  chosen Remove under Keep dressing (its vapour goes with it), Keep dressing alone, a vapour's own choice over its
  pod's, a decal's choice (a class no choice can name: ignored, the decal going or staying as its tag and the mode
  say), and choices naming actors the map no longer has (they change nothing). The Build's test now reads a vapour by
  its system's last part, as `exalt_cleanup.targets` does (it compared the whole path).
- **A choice on an actor no choice can name** is ignored by the page's twin too
  ([exalt_cleanup.js](../../tools/viewer/web/exalt_cleanup.js) `removedActors`, `taggable`: a mesh piece of the
  Build's classes or an Emitter, as `exalt_choices.py` has it), so the two sides agree on every row the cases give,
  not only those the page shows.
- **A choice naming an actor the map no longer has**: the Build passes over it (its test gives `apply` a deleted
  copy's and another export's actor beside the real choices: no tag written for either). The page drops one naming
  a copy the project no longer has as it saves (`savedCleanup`, called by
  [document_session.js](../../tools/viewer/web/document_session.js): a copy's name is never given again; the
  choice stays in memory, so an undo of the delete brings it back with the copy), and keeps one naming the map's own
  actor, deleted or not, as it keeps a record naming a piece the export lacks. The compile's note
  ([stream_edits.py](../../tools/editor/stream_edits.py) `cleanup_note`) counts the choices that name no piece or
  effect the variant places apart ("1 choice names no piece or effect the variant places (XComLevelActor_99), so it
  changes nothing"; `idle` in its record), and its kept and removed counts only those that do (`cleanup_rows`
  returns the names it places). This closes the gap the note's entry named.
- [library.py](../../tools/viewer/library.py): `PIECE_VERSION`'s comment in order (9's sentence and 10 had been left
  after 14 and 15).

Checked: bake `test_exalt_cleanup` (2 tests, with `XCOM_COOKED` at the LWR v3 lab copy), node
`exalt_cleanup_test.mjs` (the decal's case fails it before `taggable`), editor `CleanupNote` (4 tests, the new one on
the choices that name nothing), and the repo suite.
