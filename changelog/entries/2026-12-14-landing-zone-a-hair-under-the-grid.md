### No false "landing zone is outside the tile grid" on a map whose grid starts a hair over its ground

- [mission_edits.py](../../tools/editor/mission_edits.py): the compile's `landing-outside` warning held each point of
  a landing zone to the grid's bottom exactly. On a game map whose grid starts 0.00003 units over height 0, every
  zone was warned of, the map's own too, because its frame stands at height 0. A ground up to a unit under the
  grid's bottom now counts as in it, as the same check already counts a floor a unit under a level's start. Found
  by a trial agent making a map on such a base: the warning contradicted the build check, which reached every landing
  tile ([F-398](../../research/findings-register.md)).

Checked: [test_compiler.py](../../tools/editor/tests/test_compiler.py), a zone on a grid that starts a rounding's
width over its ground is not warned of and one a storey under the grid is; the test fails without the fix. The
editor's landing and zone tests pass. Not played: a warning is an editor matter.

Agent use: the corrected warning is what `mapmaker compile <key>` answers (the editor's page shows the same
compile notes); nothing new to find.
