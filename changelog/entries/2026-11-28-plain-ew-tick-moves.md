### The Plain EW tick moves to another landing zone on a map with one landing

On a map with one landing of its own (the Bar), a landing zone's **Plain EW** tick could not be moved: ticking
another zone was refused while the marks numbered the map's landings, and unticking the marked one was refused as the
last mark, so the mark moved only with its zone (Discord B13). Both rules were the page's; the Build takes any number
of marks and warns.

- **Changed:**
  - [spawns.js](../../tools/viewer/web/spawns.js) `markedEw(zones, k, ownCount)`, beside `ownSlots`: zone `k` marked;
    a mark past the map's landings comes off the marked zone next after `k` in the list, else the last marked one
    before it. The marks hand out the map's landings in list order, so the picked zone takes exactly that zone's
    landing and every other zone keeps its own.
  - [zones_wiring.js](../../tools/viewer/web/zones_wiring.js), the tick's handler: a tick is one change through
    `markedEw` (one undo step), its hint "Plain EW lands at zone 3 now, no longer at zone 1"; the untick of the last
    mark stays refused (a list with no mark goes by order), its banner now saying to tick the zone it should land at
    instead. The tick's tooltip ([index.html](../../tools/viewer/web/index.html) and the panel's) says a tick past the
    landings moves the mark.
  - The guide's Landing zones section says the tick moves.
- **Checked:** `node` ([clear_map_test.mjs](../../tools/viewer/tests/clear_map_test.mjs)): one landing, the mark
  moving either way; three landings with the pick before, between and after the marks, every other zone keeping its
  slot; under the count, no mark coming off. The browser's `clear-map` check
  ([browser_smoke.py](../../tools/viewer/tests/browser_smoke.py)) on the Bar: the tick moves the mark from the zone
  the rule names, the hint names it, one Ctrl+Z puts the marks back; the last mark's untick is refused with the new
  words.
