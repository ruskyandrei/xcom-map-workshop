### No-spawn volumes edited as boxes, and their panel line said shortly

A no-spawn volume could already be moved, stretched, copied, deleted and added in the Spawns view, but as a spawn
point: its arrows, its white handles and a new one from the Add panel kept to whole tiles and levels whatever Snap
said, and only its marker in the box's middle picked it. The game reads a volume as it stands, not by its tiles
(F-125), so it is now edited as the other boxes are:

- Its arrows and white handles go in the Snap setting's steps: smoothly with snap off, steps of 24 at fine, the tile
  lines and levels at tile (`Alt`: a side in steps of 8, as before). The Snap button shows the user's setting while a
  volume is picked, where a spawn point still holds it to whole tiles. A view's gizmo takes its least step from what
  is picked. [view_gizmo.js](../../tools/viewer/web/view_gizmo.js) (`leastSnap` a function too),
  [spawns_wiring.js](../../tools/viewer/web/spawns_wiring.js) (the gizmo, the panel's words),
  [buildings_wiring.js](../../tools/viewer/web/buildings_wiring.js) (the side's drag through `faceTo`, as a floor box's).
- A new volume from the Add panel, or a pasted one, is placed as Snap says: over whole tiles round the click at tile,
  as before; otherwise its template's size as it is, its middle over the click and its bottom on the floor there,
  each a move from where its template stands in the setting's steps.
  [spawns_view.js](../../tools/viewer/web/spawns_view.js) `volumePlace`.
- A click inside a volume's box picks it in the Spawns view, as the Buildings view picks its boxes (a marker or a
  landing zone under the pointer first; not a box the camera is in). In the normal view, with Spawn points and
  objectives on, a click on its box's edge picks it, as a floor box's, so the pieces inside stay pickable. Ctrl and
  the wheel step through the volumes' boxes too. [spawns_wiring.js](../../tools/viewer/web/spawns_wiring.js)
  (`spawnBoxesAt`, `pickSpawnBox`, `spawnClick`), [app.js](../../tools/viewer/web/app.js),
  [pick_step.js](../../tools/viewer/web/pick_step.js). The box-edge test moved from the floor boxes' code into
  [handles.js](../../tools/viewer/web/handles.js) (`boxEdgeAt`, `BOX_EDGES`), shared by both.
- The panel's "In the game" line for a volume is one short sentence of what it keeps out ("The game places no aliens
  or civilians inside it."). It said before that Long War's own pod and Meld places don't look at a volume; Long War
  Rebalance's makers confirmed that the volumes work there too, so that line is gone.
  [spawn_rules.js](../../tools/viewer/web/spawn_rules.js); the finding is noted under F-125 in the
  [findings register](../../research/findings-register.md).
- The guide's no-spawn volumes, Add panel, Spawns view, Snap and Long War sections and its table of what moves how
  say it, and its picture of a picked volume is retaken with the new line
  ([guide.html](../../tools/release/guide/guide.html), [spawns-volume.webp](../../tools/release/guide/shots/spawns-volume.webp)).
  [UI-GUIDELINES.md](../../UI-GUIDELINES.md) names the volume as a box that follows Snap, and
  [ARCHITECTURE.md](../../ARCHITECTURE.md) the new helpers. The test hooks gain `spawnPicksAt`
  ([viewer_api_names.json](../../tools/viewer/tests/viewer_api_names.json)).

Checked: [spawns_view_test.mjs](../../tools/viewer/tests/spawns_view_test.mjs) (a volume placed with snap off and at
fine) and [spawn_rules_test.mjs](../../tools/viewer/tests/spawn_rules_test.mjs) (the short line, the same under Long
War and plain Enemy Within); [browser_smoke.py](../../tools/viewer/tests/browser_smoke.py)'s spawns check (a click
inside the box picks the volume, an edge picks it in the normal view where a click inside doesn't; the side's handle
by whole tiles at tile snap and off the steps with snap off; a new volume over whole tiles at tile snap and at its
template's size with snap off) and [browser_controls.py](../../tools/viewer/tests/browser_controls.py)'s same-controls
check (no step of its own on the Snap button; its arrow smooth with snap off and in steps of 24 at fine; Shift on the
arrow copies it), with step-pick, floor-boxes, box-select and api-names, on test servers; in the editor on a test
server, a click inside the Bar's van's volume picked it. Node, viewer and repo suites. One run of same-controls after
the spawns and step-pick checks missed its diagonal cover mark click on the farm; it passed alone and in a second run
of the three together.

Known gaps: nothing here was played; the Build already wrote any box it was given (`spawn_edits.spawn_box`), so an
off-tile volume is built as one.
