### Export 55, an export with no EXALT donor said, and a donor's objects rebuild nothing on their own map

Found preparing the EXALT plan's combined runs:

- [export.py](../../tools/viewer/export.py): export 55 says every added kind's donor is in `donors` (the EXALT kinds'
  since Part E). An export 54 made on this branch before Part E had the bomb's alone under the same number, and a
  project adding an EXALT kind found no donor.
- [stream_edits.py](../../tools/editor/stream_edits.py) `donors`: a project adding a data recovery or covert extraction
  to a map whose export has no donor for it is told to open the map again (`export-version`), rather than built with
  nothing of the kind placed.
- [build.py](../../tools/editor/build.py) `stream_tile_boxes`: an added kind's donor level that none of the base map's
  records streams has its objects' old places on the donor's own map, so only their new places are seeded and
  rebuilt; a deleted donor array rebuilds nothing. (A rebuild where nothing changed could still undo diagonal cover
  marks under it, KB-22.)

Checked: [test_build.py](../../tools/editor/tests/test_build.py) `DonorTileBoxes`,
[test_stream_edits.py](../../tools/editor/tests/test_stream_edits.py) `test_an_export_with_no_donor_for_the_kind`;
the editor, viewer, node and repo suites, the bake suite's stream tile, stream copy and lanes tests. EXP-127's build
was made before the tiles fix (harmless: it rebuilds tiles where nothing changed on that map).

Also: two tests left behind by earlier commits of this branch brought up to date. [test_play.py](../../tools/viewer/tests/test_play.py)
took covert extraction as an untried kind (it works since EXP-123: a play of it misses nothing), and
[spawn_edit_cases.json](../../tools/editor/tests/spawn_edit_cases.json) held the hold area warning's old words
(written again by `test_spawn_edit_fixtures.py --write`).
