### Reviewed creating a map from the installed tools and editing it after handoff

Recorded [KB-78 to KB-86](../../KNOWN-BUGS.md) against the map maker at `4f2d4e33`. This review
changes no commands. A local trial ZIP's [launcher](../../tools/release/mapmaker.cmd) made fresh
workspaces. The bundled interpreter and headless Edge cleared Urban Bar, generated a cover block
and a light, compiled and quick-built the result. The small test deliberately lacked a landing
floor. Compile warned about it and the play check caught the missing floor.

#### Transfer review

Used separate workspace and editor stores on test ports, with the dropped requests and failed
uploads provided by the [transfer fixtures](../../tools/mapmaking/tests/patch_fixtures.py).
The following cases should become regressions for [project transfer](../../tools/mapmaking/project_patch.py).

- **KB-78.** Refuse the picture after the project is created. In the editor move the crate from
  (96, 192, 0) to (109.37, 189.5, 0) and add a mission. Fetch the id, then apply the suggested
  picture update. Revision 3 lost both edits. Recovery should change only the picture or stop.
- **KB-79.** Refuse a prefab preview, rename the imported prefab in the editor and repeat the
  import with replacement as suggested. Revision 3 restored the original name. A repair should
  preserve revision 2's changes and a replacement should require the revision reviewed.
- **KB-80.** Publish a generated map, move a light by 15.625 units in the editor and fetch it.
  Both the old generated save and the new editor save were revision 2. The old
  [generator](../../tools/mapmaking/map_generator.py) ran without warning. Put offered a move
  of −15.625 units. The preview was sufficient to see the reversal. Keep the fetched copy intact.
- **KB-82.** Give a map a different name and workspace key. Following the
  [skill](../../tools/mapmaking/skill/SKILL.md) failed until another editor project was named
  after that key, then fetched the other id. Test the example against an editor with both names.
- **KB-83.** Fetch into a workspace with the source prepared and change the
  [sound](../../tools/mapmaking/map_settings.py) from None to Forest. Exit 4 directed the caller
  to create a new project. The diff showed the requested change saved at revision 4.
- **KB-84.** Drop the first create before delivery and the retry after delivery. The command
  reported no publish, the editor held revision 1 and fetch refused the untracked copy.
  Retain pending state until the result can be reconciled.

#### Build review

**KB-81.** After building revision 2, a sound change saved revision 3. Size, build, cover and
play [checks](../../tools/mapmaking/project_checks.py) all examined revision 2 without a stale
warning. Size returned success with no findings. With the [build fixtures](../../tools/mapmaking/tests/test_map_runs.py),
a different project hash and source hash in the manifest still passed, and a baked attempt on
the same save retained the quick attempt's cover status. Bind [run evidence](../../tools/mapmaking/map_runs.py)
to each attempt and compare the current saved bytes, captured bytes and manifest before reporting a pass.

#### Generator review

- **KB-85.** With the [source fixtures](../../tools/mapmaking/tests/test_piece_sources.py), resolve
  a preferred piece before preparing its map. Save the sources, prepare the map and resolve again.
  [Cached resolution](../../tools/mapmaking/piece_sources.py) still chose the fallback where a fresh
  lookup chose the requested map.
- **KB-86.** Replace one group member and toggle break-together. The
  [layout digest](../../tools/mapmaking/map_generator.py) stayed equal. Compare relationships as
  well as geometry when ignoring freshly allocated ids.

The mapmaking, repo and release suites passed. All four deferred checks passed with `--install`,
including the Trainyard pictures, repeated generation, a deliberately broken yard and a prefab test.
The reproductions above were separate review probes. No main editor writes, game launch or new
lighting bake in this review. The [earlier game trial](../../research/experiments/EXP-151-map-makers-example-in-the-game.md)
describes what was played.
