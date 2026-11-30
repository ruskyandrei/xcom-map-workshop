### An invisible floor from the Add panel no longer jumps far up: a piece that collides with nothing is no ground

Picked from the Add panel on a project of LSmallScout_River, an invisible floor went 10527 units up wherever the
cursor was, out of sight. The ground it is fitted to took every visible piece's collision, and the base map's
background mountains (`BackgroundMountains_A.Meshes.Mountains`, scaled 80 times) have one convex hull round the whole
map: a line down from anywhere inside starts in it and took its top, 10526 up. The mountains collide with nothing,
so the game's floor trace never meets them.

- **Changed:**
  - [cover_wiring.js](../../tools/viewer/web/cover_wiring.js) `groundAt`: a piece whose export says `collides: false`
    is no ground (a ground shape made from numbers still is: the Build makes it collide). This is the ground of Fit
    to ground, the floor section's clearance line, a wall drawn from the Build menu and a spawn point placed, so
    those no longer go up there on such a map either.
  - `groundAt`, `fittedTop` and `placedFloorTop` take `on`, the piece a placement's cursor is on, measured by its
    drawn surface though it collides with nothing; [clipboard.js](../../tools/viewer/web/clipboard.js) `dropTarget`
    passes the piece it picked. A floor put on a locomotive that collides with nothing stands on its roof, as
    before; another such piece under the floor's tiles is not counted.
  - [tools/viewer/README.md](../../tools/viewer/README.md) and the guide's invisible floor list say so.
- **Checked:** on a test server, the reported project: the ground under the locomotive reads 68 (the tracks), not
  10526; a floor from the Add panel with the cursor on the locomotive's roof stands 1 unit over the roof, beside the
  train 1 unit over the ground. The browser's `cover` check
  ([browser_smoke.py](../../tools/viewer/tests/browser_smoke.py) `check_floor_on_no_collision`, on the Bar): its bus
  stop collides with nothing, and the ground under it is the street with the bus stop shown or hidden (the old
  measure gave its roof, 207); a floor placed on its roof stands on it. The `sky-ground` check, the `node` and `repo`
  suites.
- **Known gaps:** a piece the cursor is on that units walk through (a bush, a boundary sidewalk) now takes a floor
  on its top. Fit to ground then puts the floor on the game's ground under it.
