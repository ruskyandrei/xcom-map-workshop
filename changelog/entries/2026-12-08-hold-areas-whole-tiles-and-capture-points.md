### Hold areas by whole tiles only; a capture point moves by itself within its area

A data recovery's two hold areas now go by whole tiles whatever the Snap setting says, since the game draws a hold
area's border on whole tiles; and each area's capture point (the encoder, the transmitter) can be moved by itself
within its area. Takes KB-69 out (a hold area placed with Snap off left its capture point off the tile grid for good).

- **Placed** from the EXALT list ([exalt_wiring.js](../../tools/viewer/web/exalt_wiring.js) `exaltPlace`): the box at
  its default size on the tile lines (`spawns_view.js volumePlace` at tile, its bottom on a level), its group first put
  back as its level has it, so its capture point lands where the level has it in its box (Police Station's on a tile
  corner), not where an earlier edit left it. The level's box is taken to half units for the shift (its export carries
  float noise).
- **Sized** by its white handles ([buildings_wiring.js](../../tools/viewer/web/buildings_wiring.js) `moveVolumeDrag`,
  [stream_records.js](../../tools/viewer/web/stream_records.js) `holdFace`): a side to the tile lines, its top and
  bottom to the levels, at least a tile (a level) from the other side, and never past its capture point; no Alt steps.
  A no-spawn volume's sides still go by Snap. The handles' tips say so.
- **Moved** by its arrows: by whole tiles and levels, with its group, as before.
- **Its capture point** picked by itself ([spawns_wiring.js](../../tools/viewer/web/spawns_wiring.js) `movedCapture`,
  `moveMissionGroup`; `stream_records.js` `isCapturePoint`, `heldMove`): its arrows move it within its area by whole
  tiles and levels, with the rest of its group but the volume (its camera point, which the script looks at and lifts
  the fog round, F-335), held inside the box across and from a level under its bottom up to its top; one undo step.
  Its panel's Group line and how-to line say so ([spawns_view.js](../../tools/viewer/web/spawns_view.js)
  `identityLines`), and the hint when it has no room.
- **The compiler** ([compiler.py](../../tools/editor/compiler.py) `stream_groups`): a hold area's volume is left out
  of the group-split check, so a capture point moved within its area with its camera point warns of nothing; one moved
  without its camera point still splits its group, and `mission-capture-outside` warns when the point stands outside
  the box.
- The panel's line about sides part way across tiles now says a side dragged goes to a tile line, and for an added
  mission's area that Off the map, then Place, puts the area and its capture point back on the tiles.
- The guide's EXALT view section, its controls table and its mission objects paragraph
  ([guide.html](../../tools/release/guide/guide.html)) say all this.

Checked: [stream_records_test.mjs](../../tools/viewer/tests/stream_records_test.mjs) (sides to the tile lines and
levels, a tile from the other side, stopped at the capture point; the point's move held to its box, back in from
outside, no room); [test_compiler.py](../../tools/editor/tests/test_compiler.py) (an area moved away from its point:
no split, the point outside; the point taken without its camera point: split; point and camera moved within a sized
area: nothing); the `editor`, `node`, `viewer`, `release` and `repo` suites; `browser_smoke.py --projects --only
exalt` on a test server, which now drags a Police Station hold area's side with Snap off (a whole tile), moves its
transmitter by itself (its camera with it, the box unchanged, held at the west side), has the west side stop at it,
and places a data recovery's hold areas on Bar with Snap off (sides on the tile lines, the capture points on tile
corners, and again after the point was moved: back where the level has it). On the tester's URB_SmallCemetery project
(a test server with a scratch cache, headless): the encoder moved a tile with its camera point, held inside its box,
and Off the map then Place with Snap off gave a 7 by 6 box on the tile lines with the encoder on a tile corner. Not
played in the game.
