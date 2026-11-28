### One edit to every picked light

With several lights picked, the light panel showed and changed the active light alone (Discord S25); Solo already took
them all.

- **Changed:**
  - [light_rules.js](../../tools/viewer/web/light_rules.js) (pure): `sharedLightValues(list)`, per value the one the
    lights share or `MIXED` (the colour per channel, the cones over the spot lights alone as their fields show them,
    the counts of spot and point lights), and `lightChange(kind, values, change)`, what one change does to a light
    (a cone dropped on a point light, a value it has no value for dropped, a cone that would cross its other refused).
  - [lights_wiring.js](../../tools/viewer/web/lights_wiring.js): `lightTargets()` (the picked lights that can be
    edited, the active one first); `changeLight` applies a change to each in one undo step; a typed colour channel
    (`commitChannel`, moved here from app.js) changes that channel on each light, each keeping its others, and the
    colour picker sets the whole colour on all; a cone one spot light can't take is set on the others and the hint
    says how many were left. The panel reads "3 lights · 2 spot, 1 point", a field is empty with "mixed" where they
    differ, the On tick indeterminate; a note says the cones go to the spot lights and names the view-only lights
    left as they are. The handles in the view stay the active light's, and their hint says to type a value in the
    panel for all. [app.js](../../tools/viewer/web/app.js)'s channel handler calls the wiring.
  - The guide's light panel list gains an item for several lights.
- **Checked:** `node` (a new [light_rules_test.mjs](../../tools/viewer/tests/light_rules_test.mjs)); the browser's
  `lights` check ([browser_smoke.py](../../tools/viewer/tests/browser_smoke.py) `check_light_set`, on the Bar): a spot
  and a point light picked: the kind line, a mixed field, a brightness to both in one undo step, red typed alone
  (each keeps its green and blue), the picker, an outer cone to the spot alone, the On tick indeterminate and then
  set on both, a radius handle drag changing the active light alone with its hint.
- **Known gaps:** a reach and a glowing piece are shown for the active light alone, as are its handles.
