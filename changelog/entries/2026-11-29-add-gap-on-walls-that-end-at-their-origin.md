### Add gap on a free-form wall that runs behind its origin

The wall panel's Add gap stayed greyed out on a free-form made wall whose span does not start at its origin: one
flipped about its origin, or whose start was dragged back past it, runs from x0 = -2013.5 to x1 = 0, say (the four
walls of a room on LAbductor_FarmOutskirts). The rule that finds the free tile for a new gap counted the wall's tiles
as x1 / 96 from 0, which gave such a wall none.

- [walls.js](../../tools/viewer/web/walls.js) `withOpening`: the tiles a new gap may take are the whole tiles from the
  wall's origin that its span holds whole, between x0 and x1, the one nearest the span's middle first. A wall that
  starts at its origin, as drawn, gets the tiles it got before (a part tile at a free-form wall's far end no longer
  counts: a gap there would have passed the wall's end).
- Checked: [walls_test.mjs](../../tools/viewer/tests/walls_test.mjs) with that wall's numbers (its existing gap kept,
  the new one at -1056 to -960), a start a little behind the origin, one with no whole tile, and one from 0. On a test
  server with a copy of the project, the wall picked has Add gap on, and a click adds the gap in its middle tile, one
  undo step. Also the node and repo suites.
- Known gaps: none found.
