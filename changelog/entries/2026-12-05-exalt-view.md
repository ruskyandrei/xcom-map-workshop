### The EXALT view: hold areas, arrays, wave sets and several markers picked

The EXALT missions plan's page parts (Parts C and F, B1, D-1 to D-4), in a view of their own, **EXALT**
(`Shift+T`), whose row in the Views list shows only while the project serves a data recovery or a covert extraction
(the map's own record or an added kind); when it stops, the view goes back to Normal. The view switches the header's
mission to one of the two and draws that level's parts over everything; the Spawns view keeps the pods and the other
points, and the Normal view's Spawn points and objectives switch shows both views' markers.

- A hold area is drawn as its box, tinted by its place in the order (violet first, orchid second, the panel naming it
  by that place: the script's names are not the game's objectives', EXP-55), picked by a click inside it; picked,
  the floor tiles it takes in (the compiler's rule: a saved floor tile whose middle is inside the box, its piece not
  deleted or moved) are filled and counted in its panel. Its white face handles size it in the Snap
  setting's steps and write the stream override's `box`; its arrows move its group by whole tiles. Its panel has Turns
  to capture (1 to 9: the turns EXALT must stand in it unblocked to take it; a soldier in it blocks the hack) and
  Order (First or Second: one undo step writes both areas' `sequence`), and As the map has it.
- The evac is one read-only marker at its floor marker: no arrows, no delete, its panel saying it follows the landing
  the mission uses, with a button to the Landing zones view. A level's own landing is not drawn as markers.
- Several markers picked (Shift or Ctrl+click, box select), never with pieces, zones or marks: the gizmo moves them as
  one by whole tiles and levels, one undo step; Ctrl+C, Ctrl+X, Ctrl+V, Ctrl+D, Shift+drag, Delete, Mirror and [ ]
  act on those that take them, the hint naming the rest; their panel says what they are.
- The view's flyout lists the level's wave sets by what starts each ("By turns", "After EXALT takes the first hold
  area", "Array 2's reinforcements": `waveSetWords`, the twin of missions.py's `wave_set_words`, passing the shared
  cases) with their point counts; a click picks a set's points and rings them, Shift+click adds another's; a reinforcement point's panel
  names its sets.
- An array's panel names the reinforcements it calls, Select its points, and its number (`values.array`); Ctrl+D,
  Copy and Shift+drag add an array (an added record with `kind: 'radar'` and `from`), the Add panel's Radar array
  places one with a click, and Delete writes the level's array `deleted` (drawn pale, Restore).
- An added mission's parts still at their donor places are counted by kind in the flyout, a row picking those left,
  and Points onto the map puts the reinforcement points picked (else every one) that stand off the grid, over no
  floor or inside a piece on the nearest free floor tile, one undo step.

Where: [exalt_wiring.js](../../tools/viewer/web/exalt_wiring.js) (the view, its flyout and panel sections),
[spawn_selection.js](../../tools/viewer/web/spawn_selection.js) (several markers),
[stream_records.js](../../tools/viewer/web/stream_records.js) (the stream records and the floor tile, order and
placing rules), [spawns_wiring.js](../../tools/viewer/web/spawns_wiring.js),
[spawns_view.js](../../tools/viewer/web/spawns_view.js), [missions.js](../../tools/viewer/web/missions.js),
[views.js](../../tools/viewer/web/views.js), [buildings_wiring.js](../../tools/viewer/web/buildings_wiring.js) (the
hold area's face handles, box select of markers), [document_state.js](../../tools/viewer/web/document_state.js),
[navigation.js](../../tools/viewer/web/navigation.js), [clipboard.js](../../tools/viewer/web/clipboard.js),
[index.html](../../tools/viewer/web/index.html), [style.css](../../tools/viewer/web/style.css); the guide's new
section (The EXALT view), [ARCHITECTURE.md](../../ARCHITECTURE.md) and [UI-GUIDELINES.md](../../UI-GUIDELINES.md).

Checked: node tests [stream_records_test.mjs](../../tools/viewer/tests/stream_records_test.mjs),
[missions_test.mjs](../../tools/viewer/tests/missions_test.mjs) (with the shared wave set cases) and
[spawns_view_test.mjs](../../tools/viewer/tests/spawns_view_test.mjs); the node, viewer and repo suites; headless
browser checks on a test server: the new `exalt` check
([browser_exalt.py](../../tools/viewer/tests/browser_exalt.py): Bar, the Police Station's data recovery, the Liquor
Store's covert extraction) and `api-names`, `streams`, `spawns`, `mirror-tiles`, `same-controls`, `step-views`.

Known gaps: no export yet has an added kind's EXALT donor on this branch, so the flyout's placing rows and Points onto
the map are checked by the node tests only; the guide's section has no picture yet. The build window lists what
build.py passes it (the warnings whose codes start `mission-` or `spawn-`), and a row naming an EXALT level's part
opens the EXALT view on it; `landing-mission`, `landing-exalt` and the notes `mission-evac` and `mission-array-far`
show there once build.py passes them.
