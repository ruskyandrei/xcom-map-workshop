### The Flags group shows the floor the Build gives low scenery, and Floor off keeps it scenery (F-289)

A reported body (Act1_IntroLevel's `XComLevelActor_439`, 31.6 high, no collision), moved into a grown grid with Blocks
walking, Gives cover, Blocks sight and Mouse picks it off, was stood on in the game while the Flags group showed its
Floor off. The Build gives a level piece that collides with nothing and is no taller than 32 collision and a floor
where it reaches it (F-100: a copy or a moved piece in the tile grid, the map's own past its far sides on a grown
grid), and only an explicit Floor off stops it.

- One rule for the three: [piece_flags.py](../../tools/viewer/piece_flags.py) `SCENERY_LOW`, `low_scenery` and
  `scenery_floor`, and the limits `scenery-floor` and `scenery-floor-off`; [piece_flags.js](../../tools/viewer/web/piece_flags.js)
  `lowScenery` and `sceneryFloor` are the twins, held to it by the parity cases' new `scenery` section
  ([test_piece_flags.py](../../tools/viewer/tests/test_piece_flags.py), [piece_flags_test.mjs](../../tools/viewer/tests/piece_flags_test.mjs)).
- The page: [flags_panel.js](../../tools/viewer/web/flags_panel.js) plans such a piece on what the Build leaves of it
  (`sceneryReached`): its Floor row on with the reason, its other rows taking effect; Floor off is kept in the project
  and says the piece keeps no collision; Floor on again lets the request go. [zones_wiring.js](../../tools/viewer/web/zones_wiring.js)'s
  zone notes leave out a map piece whose Floor the project turns off, as the compiler does.
- The compiler: [flag_edits.py](../../tools/editor/flag_edits.py) plans the same (`scenery`), warns
  `flags-scenery-floor` when walking, cover and sight are all off on such a piece with its Floor on, and counts a copy's
  floor with it. [floor_edits.py](../../tools/editor/floor_edits.py) `scenery_reaches` says where the Build reaches;
  [mission_edits.py](../../tools/editor/mission_edits.py) `stage_asked` and `stage_grid_now` read the project's grid
  before `stage()` has run, which reports the same problems as before from them.
- The Build: [native_copy.py](../../tools/bake/native_copy.py) and [shell.py](../../tools/bake/shell.py) take "collides
  with nothing" as the export does (`collides`), where they read the actor's `bCollideActors` alone; the pieces that
  differ are not low.
- The guide's Flags section says when the Build gives such a piece collision ([guide.html](../../tools/release/guide/guide.html)).
- Checked: the `viewer`, `editor`, `node` and `bake` suites, with new tests (the compiler's `SceneryFloorTests`, the
  Build's `test_a_moved_body_is_floor_until_its_floor_is_off` on Act1_IntroLevel); the reported project compiled, the
  warning on the body alone; the browser check `flags-scenery-floor` on URB_PoliceStation (in the smoke's police run).
- Known gaps: the height test still takes some decoration (grass patches, floodlights, trash piles) for ground by
  default, now shown; placing on such a piece (`groundAt`) still counts it as no ground. Not played in the game: the
  Build's handling of Floor off is the one the piece flags plan built.
