### Clear map clears Long War's patch levels on their own; known bug KB-39 (F-265)

A report on a project built on URB_Bar, its pieces deleted by hand: invisible cover and sight blockers where the map's
dumpsters and moving vans stood. Long War's `patch_bar` puts 15 hidden cover blocks (`CoverPatch` box meshes) in
place of those pieces. The Build streamed the level with the edited map and took out only its hidden ladders for the
deleted ladders. 24 of the 40 exported maps have such blocks.

- [KNOWN-BUGS.md](../../KNOWN-BUGS.md): KB-39, with the workaround below.
- [The findings register](../../research/findings-register.md): F-265, with the blocks, why they stay, the maps that
  have them and the fix to make (take a block out with the piece it stands in, as a ladder's helper is).
- Clear map's window has a seventh row, **Long War's patch levels**, with the count of the levels the project's
  missions stream and their hidden pieces. Cleared, the built map's records stream none of them, as a cleared map's
  do (KB-23), and nothing of the map's own goes. A map whose pieces were deleted by hand can drop them later without
  being cleared again. The row is greyed on a map with none, or once the pieces are cleared. A note says that the
  map's pieces stay as the original made them.
  - [clear_parts.js](../../tools/viewer/web/clear_parts.js): the `patches` part (never keeping the outside),
    `patchesDropped`, `patchLevels`. [clear_map.js](../../tools/viewer/web/clear_map.js): the row's count, chip and
    note; the patch levels' pieces and lights are not drawn once dropped. [cutaway.js](../../tools/viewer/web/cutaway.js)
    and [diagonal_wiring.js](../../tools/viewer/web/diagonal_wiring.js) follow the same rule.
    [index.html](../../tools/viewer/web/index.html): the row and its tooltip.
  - Project schema 13 (`cleared.patches`): [project.js](../../tools/viewer/web/project.js),
    [projects.py](../../tools/viewer/projects.py), [compiler.py](../../tools/editor/compiler.py). `cleared: true` of
    schema 1 to 8 still reads as the first four parts.
  - [mission_edits.py](../../tools/editor/mission_edits.py): `dropPatches` with the part, and the note
    `patches-dropped` naming the levels. [compiler.py](../../tools/editor/compiler.py) hands the Build's clear_level
    no part for it. [native_copy.py](../../tools/bake/native_copy.py) lists it with no classes.
    [build.py](../../tools/editor/build.py): the part alone is a change to build; the log says why the patch levels
    are left out.
  - [The guide](../../tools/release/guide/guide.html) and
    [research/editor-contracts.md](../../research/editor-contracts.md) describe the row and the schema.
- Checked: the editor, viewer, node and repo suites. A new compiler test covers the part alone, with others and with
  the pieces. The page's unit tests cover the parts. The browser smoke test's clear-map check covers the row, its
  count, a clear of it alone, its chip and the undo. The reported project compiled with the part ticked:
  `dropPatches`, no `streamHides`, the note naming `patch_bar` and `patch_hide_randomized_objects`. A quick Build of it
  wrote records that stream neither.
- Known gaps: not played. The guide's picture of the window shows six rows until its pictures are retaken. KB-39
  stays open until a block goes with its piece by itself.
