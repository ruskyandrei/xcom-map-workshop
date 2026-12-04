### A building mirrored whole from its boxes' panel; the pose rule takes a piece's size

**Mirror on a building picked whole.** A building's boxes picked outside the Buildings view (with the pieces in them,
or alone) show the boxes' panel, not the piece panel, so the Place fold's Mirror buttons were out of reach and only
Alt+X and Alt+Y mirrored it. The boxes' panel now has its own Mirror row, X and Y, doing the same: every box and the
pieces picked with it reflected across one plane through the tile line or tile middle nearest the pivot, one undo
step, Shift for a mirrored copy. ([index.html](../../tools/viewer/web/index.html) `volumeMirrorX`, `volumeMirrorY`,
wired in [app.js](../../tools/viewer/web/app.js).)

**A ladder mirrored faces the mirrored wall.** A door, ladder or physics asset is mirrored by its place and facing,
flipping its own axis nearest the mirror's normal. A ladder stands ahead of its pivot, against the wall it climbs (18
to 48 units on URB_Bar). So a ladder facing a wall parallel to the mirror kept its facing, and mirrored to the far wall
it stood 66 to 96 units off it, facing away. A ladder now flips its own Y or Z, as a light does, so its facing is
reflected and it stands against the mirrored wall ([mirror.js](../../tools/viewer/web/mirror.js) `mirrorPlace`). A
door's leaf is centred on its pivot, so it lands in its mirrored frame either way and keeps its hinge side.

**The pose rule with a size.** Ladders, doors, cars, vans and fracturing pieces keep what the map saves per tile only on
their original's tile grid. The rule measured a pose as a move of the original's pivot, so a fracturing wall mirrored
across a tile line (its pivot moved by no whole number of tiles, its tiles mapping exactly) was called off the grid:
the Off the grid chip showed and the Build warned. Now the rule takes the piece's size. It works with the full move
M = A(pose) · K · A(source)⁻¹:
- a mirror (each factor 1 or -1) keeps the rule when M keeps up up and maps the tile grid onto itself, that is quarter
  turns and mirrors across tile lines or tile middles, with whole storeys up;
- any other size never keeps it ('its size'), and nor does a mirror upside down;
- the nearest pose on the grid, which Align to game pose and the Build's warning give, turns the yaw so that the
  move's turn is whole and puts the grid's corner on a corner; where no pose can, there is none and the warning says
  the piece is sized.

Where: [compiler.py](../../tools/editor/compiler.py) (`grid_move` and `nearest_grid_pose` with `size`;
`sized_grid_move`, `sized_nearest_pose`, `on_grid`; `grid_rule` and its callers pass the record's size), the page's
twin [poserule.js](../../tools/viewer/web/poserule.js) (`gridMove`, `nearestGridPose` with `size`),
[gizmo.js](../../tools/viewer/web/gizmo.js) `recipeMove` (Align to game pose), [selection.js](../../tools/viewer/web/selection.js)
`gridNow` and the chip's words.

**Align read sized pieces wrongly.** [align.js](../../tools/viewer/web/align.js) read a piece's actor with its render
matrix's size still in it. Align to game pose, Align's Turn and Align to level then worked on a scaled matrix for a
sized or mirrored piece. It now reads it with the size divided out (gizmo.js `unsizedActor`).

Checked:
- the shared cases [pose_rule_cases.json](../../tools/editor/tests/pose_rule_cases.json): seven new cases of a
  fracturing wall mirrored on and off the grid, turned, half turned by its size, sized and upside down, read by
  `test_compiler.test_the_pose_rule_cases` and [shared_cases_test.mjs](../../tools/viewer/tests/shared_cases_test.mjs);
- the browser check `mirror-building` ([browser_size.py](../../tools/viewer/tests/browser_size.py)): URB_Bar's bar
  picked whole, 357 pieces and 8 boxes; the boxes' panel's Mirror X reflects every box and a normal piece across the
  tile middle at x -432, the piece turned over, one undo step, its 35 fracturing pieces still on their grid; undo puts
  all back; a ladder mirrored alone, its box the reflection of its box;
- the browser checks `mirror`, `align` and `typed-pose` on a test server; the node and editor suites.
