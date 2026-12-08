### A hold area's floor tiles counted as the game counts them

A tester's data recovery on URB_SmallCemetery showed a hold area working a tile further out on each side than the
editor's filled tiles, its border running over the steps round the platform (F-362).

- The page's count ([stream_records.js](../../tools/viewer/web/stream_records.js) `holdTiles`) takes a floor tile
  whose middle is within 14 units of the box across, inside or out, and whose floor is under the box's top and less
  than 128 under its bottom: a unit's body as the game's hold area touches it (`XComUnitPawn`'s collision cylinder,
  14 round, from its floor to 128 over it). Before, only tiles whose middle was inside the box counted. It also leaves
  out a tile with another of its column less than 128 over it (`standingTiles`, a unit's height, where it was one
  level), so the ground's surface inside a raised platform no longer counts.
- The panel ([exalt_wiring.js](../../tools/viewer/web/exalt_wiring.js) `holdSection`) says how many of the counted
  tiles lie outside the border the game draws 16 units inside the box, and that sides on tile lines make the two
  agree (`pastBorder`).
- The compiler's warning for a hold area with no floor tile
  ([mission_edits.py](../../tools/editor/mission_edits.py) `mission_objects`, `PAWN_RADIUS`, `PAWN_HEIGHT`) uses the
  same reach, by levels.
- The guide's hold area paragraph ([guide.html](../../tools/release/guide/guide.html)) says what counts and where the
  game draws the border.
- [KNOWN-BUGS.md](../../KNOWN-BUGS.md): KB-69, a hold area placed with Snap off leaves its capture point off the tile
  grid, where its whole-tile arrows can't bring it back.

Checked: [stream_records_test.mjs](../../tools/viewer/tests/stream_records_test.mjs) (the reach across on both sides
at 14 and 15 units, under the bottom and at the top, the tiles past the border, a surface 64 under another left out),
[test_stream_edits.py](../../tools/editor/tests/test_stream_edits.py) (a box 14 units past the floor's last middle
warns of nothing, 15 warns); the `editor` and `node` suites; `browser_smoke.py --projects --only exalt` on a test
server. The tester's project opened on a test server with a scratch cache (headless): its first hold area fills 56
floor tiles (the platform's 30, the walk at 64 and the steps at 106 and 107; it filled 48 before, 18 of them inside
the platform), the panel naming 26 outside the border; its second, whose sides fall 23 units or more from any middle,
still fills 28. Not played in the game since the fix.
