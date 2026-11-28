### A pasted invisible floor stands just over the ground under its tiles (KB-4 out)

KB-4 said a pasted invisible floor wider than a tile sat by the ground under its first tile. What was true: the Add
panel's floor (always one tile) was measured under its one tile, which is right; a **pasted** floor had no ground
measure at all, its corner going to the drawn surface under the cursor, 0 over it, on flat ground too. Fit to ground
gives the whole floor one height, 1 unit over the highest ground under its tiles' centres.

- **Changed:**
  - [cover.js](../../tools/viewer/web/cover.js) `frameOf(matrix)`: `coverFrame` split, so a floor's tiles can be asked
    at a place it is not at yet.
  - [cover_wiring.js](../../tools/viewer/web/cover_wiring.js) `fittedTop(centres)` and `placedFloorTop(c, matrix, z)`:
    one measure, used by Fit to ground and by a placement (a floor that covers no tile's centre takes the tile under
    its middle).
  - [clipboard.js](../../tools/viewer/web/clipboard.js): `startPlacing` marks a clip that is one invisible floor and
    nothing else (the Add panel's, a Ctrl+V of a copied one, one carried from another map), and `dropTarget` fits its
    top where it would land, turns included. A move, a resize, a typed height and a Shift+drag copy keep the authored
    height; a paste of several floors or of a floor with other pieces keeps its arrangement. The height is the
    placement's own under every Snap setting; nothing is rounded.
  - The guide's invisible floor list and [tools/viewer/README.md](../../tools/viewer/README.md) say so.
  - [KNOWN-BUGS.md](../../KNOWN-BUGS.md): KB-4 taken out.
- **Checked:** `node` ([cover_test.mjs](../../tools/viewer/tests/cover_test.mjs)): the tiles a floor covers at a
  place, turned a quarter, off the tile lines, and none. The browser's `cover` check
  ([browser_smoke.py](../../tools/viewer/tests/browser_smoke.py) `check_floor_paste`, on the Bar): a two-tile floor
  copied and pasted reads "Its top is 1 unit … over the ground"; a typed Z keeps its height (21 units over); a
  Shift+drag copy keeps the height it was dragged at.
- **Known gaps:** the ground is looked for from 96 over the place picked, as Fit to ground does: a triangle-collision
  piece's ground more than 96 over the picked point is missed there.
