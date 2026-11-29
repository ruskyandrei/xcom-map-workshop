### Walls, rooms, floors and ground drawn in the Game look stand on the ground, not in the sky

A made piece drawn while the view was in the Game look could not be seen, neither its ghost while it was drawn nor
the piece once made, though the hints, the piece panel and the edit count said it was there. The drawing took its
floor from the height of the map's surface under the point pressed, and in the Game look the map's own sky dome is
shown and counted as a piece: a line down from inside the dome starts in its one collision solid, whose top was taken
as the ground (68157 on URB_Bar, 65970 on LAbductor_FarmOutskirts). The wall was drawn and made that far up, out of
sight.

- [cover_wiring.js](../../tools/viewer/web/cover_wiring.js) `groundAt` leaves out the sky's pieces (a map's sky domes
  and their ground plane, `environment` in the export), as picking already did (scene_pieces.js `shownHit`). It is
  the editor's height lookup under a point, so invisible floors fitted to the ground (and their clearance over it)
  and spawn points and no-spawn volumes placed from the Add panel read the ground in the Game look as in the Neutral
  one too.
- The same rule for the two other lines cast through the scene that took any shown piece: the Diagonal cover view's
  tile under the cursor ([diagonal_wiring.js](../../tools/viewer/web/diagonal_wiring.js) `tileAt`) and the floor
  under a light ([lights_wiring.js](../../tools/viewer/web/lights_wiring.js) `floorBelow`).
- Checked: a new `sky-ground` check in [browser_smoke.py](../../tools/viewer/tests/browser_smoke.py) on URB_Bar (its
  two night domes): in the Game look, with both domes shown, the ground under a street point is the Neutral look's
  (48), and a wall drawn there from the Build menu has its ghost and the wall by the ground. Without the fix it fails
  (68157). Also seen by hand on a test server in the Game look on LAbductor_FarmOutskirts (a wall and a room), and
  the `diagonal` and `lights` checks, the repo and node suites.
- Known gaps: none found. A project's chosen sky (Map settings' Sky row) is drawn apart from the map's pieces and
  never was in these lookups.
