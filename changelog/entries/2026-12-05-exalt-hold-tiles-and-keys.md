### The EXALT view: a hold area's floor tiles show under what stands over them, and Delete and Ctrl+D on one mission object say why

- **A hold area's floor tiles** (KB-57, out of [KNOWN-BUGS.md](../../KNOWN-BUGS.md)). The picked hold area's tiles are
  drawn as View options' floor tiles are (`floorQuad`, now exported from
  [view_layout.js](../../tools/viewer/web/view_layout.js), with a polygon offset), and drawn again faintly over
  everything, as the box's lines are, so the tiles of a hold area inside a building show through the pieces over them
  ([exalt_wiring.js](../../tools/viewer/web/exalt_wiring.js) `drawHoldTiles`). The Police Station's first hold area
  had all its fill hidden by the station's pieces over the room, which the depth test kept in front.
- **Tiles a unit can stand on.** The panel's count, the drag hint's and the fill leave out a tile with another of
  its column less than a level over it: a slab under a raised floor (that room's tiles at 64, under its floor at 80).
  The panel now says 42 floor tiles, all at 80 up, where it said 84 at 64 and 80
  ([stream_records.js](../../tools/viewer/web/stream_records.js) `standingTiles`). The compiler's check for a hold
  area with no floor tile left is the same either way: a column's top tile is never left out.
- **Delete and Ctrl+D on one mission object** (KB-58, out of the register). With one hold area, capture point,
  operative's point or reinforcement point picked, the hint now says why it is left ("… not deleted: a mission's
  object is the mission's own: its script counts on it"), as it does with several picked
  ([navigation.js](../../tools/viewer/web/navigation.js)). Ctrl+C's hint says it once: "It isn't copied: a mission's
  object is the mission's own" ([spawns_wiring.js](../../tools/viewer/web/spawns_wiring.js)).

Checked with the node suite (a case for `standingTiles` in
[stream_records_test.mjs](../../tools/viewer/tests/stream_records_test.mjs)), the repo suite, and the headless EXALT
check on a test server ([browser_exalt.py](../../tools/viewer/tests/browser_exalt.py), which now presses Delete,
Ctrl+D and Ctrl+C on one hold area and reads the hints). The Police Station's first hold area was also looked at
headless, picked in the Full scene: its 42 tiles show faintly through the pieces over them.
