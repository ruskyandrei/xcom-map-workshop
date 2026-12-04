### A sized ladder keeps its size in Long War, and the size tool plan's last family run

The size tool plan's stage Z3 run ([EXP-119](../../research/experiments/EXP-119-sized-doors-ladders-bodies.md))
sized two of URB_Bar's ladders, two of its doors and two of its bodies in place, and played them in the game.

Doors and bodies keep their sizes and behave as the game's own
([F-323](../../research/findings-register.md)):
- sized doors open, are walked through, and block a soldier's own sight when shut; open, they lie flat along the
  wall as the map's own doors do;
- sized bodies rest at their sizes.

The ladders came back at their own size: Long War's patch scripts set every ladder of the map's kinds to
DrawScale3D (1, 1, 1.001) when the battle loads ([F-322](../../research/findings-register.md)). Changed:
- **The Build puts a ladder's size on its mesh components' Scale3D**, which those scripts leave alone, and keeps the
  ladder's DrawScale3D its donor's ([native_copy.py](../../tools/bake/native_copy.py) `mesh_sized`, `mesh_scale`,
  `check_sizes`; the copy's section gives `meshScale3D`). Only where each component stands at the actor, as the
  map's ladders do. In a second run a ladder sized 1.15 as tall was drawn above the parapet and gave no climb, as
  the compiler warned, and one half as deep climbed.
- **The climb's points of a sized ladder** are 76 along its facing and its scaled height plus 8 up, as the compiler
  counts them. Two places counted otherwise and now count the same:
  - the bake's link predictor, which put the offsets through the scaled matrix
    ([tile_links.py](../../tools/bake/tile_links.py) `ladder_points`);
  - the page's end marks, which took the unsized height ([ladders.js](../../tools/viewer/web/ladders.js)
    `ladderHeight`, [selection.js](../../tools/viewer/web/selection.js), with
    [ladders.py](../../tools/viewer/ladders.py) `height` as its twin, used by
    [floor_edits.py](../../tools/editor/floor_edits.py)).
- Documents updated:
  - section 19 of [research/editor-contracts.md](../../research/editor-contracts.md);
  - the native ladder notes ([research/native/ladder-links.md](../../research/native/ladder-links.md), a dated note);
  - the guide's Size section (a sized ladder needs a floor at its new top; a sized door works as the map's own).

Checked:
- [test_sized_copies.py](../../tools/bake/tests/test_sized_copies.py): a ladder's copy keeps its DrawScale3D, its
  component's Scale3D is the size, and it is drawn 0.8 as tall;
- [test_tile_links.py](../../tools/bake/tests/test_tile_links.py): the predictor's points match the editor's at any
  yaw and size;
- `ladder_cases.json`: sized heights, for [test_ladders.py](../../tools/viewer/tests/test_ladders.py) and
  [ladders_test.mjs](../../tools/viewer/tests/ladders_test.mjs);
- the browser check sized-pieces on a test server: a ladder sized 1.15 as tall has its top tile a level up and no
  climb, as in the game;
- the viewer, editor, node, repo and release suites, and the bake suite's sized, ladder, tile-link and native-copy tests.

Gaps:
- Whether the game scales a ladder's climb with a scaled actor is still unseen: no map scales one, and the Build no
  longer does.
- Whether a shut sized door stops a squadsight shot was not tried.
