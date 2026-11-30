### A diagonal cover mark stands on its tile's floor as the scene has it now, not the base map's saved floor

On new_farm_map_complete (a cleared map with a crashed small scout laid over the farm's old ground), a mark put on the
tile beside the scout door's left pillar was drawn some 42 units in the air: the Diagonal cover view drew a mark at
the map's saved floor for its tile (the export's baked tiles, from before the clear), and there the farm had
something raised (saved floor 50) where the scout's floor now stands at 11. The mark itself went on the right tile
(level 0, as the game counts it); only its drawing, its gizmo and its corner dots stood off the floor. The other
marks round the scout drew 11 under the floor (saved floor 0), unseen. A map's own mark moved to another tile kept its
home tile's floor too.

- **Changed:**
  - [diagonal_wiring.js](../../tools/viewer/web/diagonal_wiring.js) `measuredFloor`, `floorOf`, `floorHere`: a tile's
    floor is the ground a line down through its middle meets within its level, as the game's floor trace looks (30
    over the level's middle to 34 under it), by `groundAt` (the map's collision; pieces that collide with nothing left
    out), kept until the scene or the map's collision changes; the map's mark's own floor, the saved floor, the
    pointer's and the level's bottom only where it finds none. The tile under the pointer takes a surface within 16
    of that floor as the tile's (`tileAt`).
  - [app.js](../../tools/viewer/web/app.js): the Diagonal cover view is given `groundAt`.
  - [cover_wiring.js](../../tools/viewer/web/cover_wiring.js) `groundAt`: a piece whose world matrix waits for the
    next frame (a pose just set or undone: the gizmo's apply only flags it) has it made before it is measured; an
    undo's refreshes measured the piece where it had been.
- **Checked:** on a test server, the reported project: a mark put on (23, 42, 0) by the pillar stands 3 over the
  scout's floor (its gizmo at 14, at 53 before). The browser's `diagonal` check
  ([browser_diagonal.py](../../tools/viewer/tests/browser_diagonal.py), on CsmallScout_Farm): the scout's floor piece
  under its marked corner (39, 12, 0) raised 20 units, the picked mark's gizmo rises 20 with it, and is back after the
  undo (the saved floor stays where it was). The `cover` and `sky-ground` checks, the `node` and `repo` suites.
- **Known gaps:** a tile whose floor is a piece that collides with nothing (which the game doesn't stand on either)
  falls back to the saved floor.
