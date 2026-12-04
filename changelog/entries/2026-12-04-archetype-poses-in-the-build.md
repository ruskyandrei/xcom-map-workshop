### The Build reads a piece's place through its archetype, as the editor does (F-317)

A placed actor saves only what differs from its archetype: 92 of URB_Bar's level actors take their turn from it (the
stool `XComDestructibleActor_100`, the sedans' glass `XComFracLevelActor_42` and `_50`, the street lights, emitters,
the landing's soldier points and player start), and on many maps props and level actors take their place from it too
(URB_PoliceStation's `XComFracLevelActor_58`). The editor's export reads poses through the archetype, but the Build
read many with the actor's own properties, so for these it worked with a box at the map's origin or unturned and with
moves started from no turn. F-108 had fixed this for the stream copy alone.

- One reader of where the map places an actor: [native_copy.py](../../tools/bake/native_copy.py) `placed_pose`
  (`Package.effective` for Location and Rotation). `stream_copy.pose` and `native_effects.pose_of` are gone into it.
- Read through it now, for geometry: in [native_copy.py](../../tools/bake/native_copy.py) a hidden piece's box where
  none is given, the copies' starting poses (their fragment columns and heights, the effects they carry, door and
  neighbour columns, the cutaway floor a copy joins), a copy's kept turn when its record gives none, a van's volumes,
  the boxes of flags and blasts in place and of a break group's map pieces, a clear's keep-outside test, the diagonal
  carry and `copy_children`' distances; [buildings.py](../../tools/bake/buildings.py) `piece_box` (a floor candidate's
  box) and a floor's emitters; [prop_state.py](../../tools/bake/prop_state.py) `state_box`;
  [native_effects.py](../../tools/bake/native_effects.py) `carry`, the lanes' `before` and read-back;
  [native_spawns.py](../../tools/bake/native_spawns.py) a based player start's base, the take-out boxes, the lane's
  `before` (so a pod or Meld point turned to its archetype's turn is left to the archetype, and one turned off it is
  written) and its read-back; [shell.py](../../tools/bake/shell.py) the squad's places, the scenery boxes and the ground
  plane's template; [frac_walls.py](../../tools/bake/frac_walls.py) `even_light`'s nearest pieces.
- [scene_metadata.py](../../tools/viewer/scene_metadata.py) `landing_metadata` reads a landing actor's place and turn
  through the archetype (`savesRotation` still says whether it saves its own), so a moved landing's player start turns
  from its own turn, as LWR's mutator turns it. A re-export carries the same; of the turns that change (soldier points
  and player starts: every frame saves its own), the page reads only a frameless landing's soldier spots', to draw
  them, so the export's number is unchanged.
- Left as they were, and why: what the Build writes still asks what an actor saves (`stream_copy` and
  `native_spawns` leave a turn that does not change to the archetype; `add_volume` zeroes a template's own turn), and
  the code that reads volumes alone (`brush_box`, `hull_box`, `volume_sphere`, the cursor, floor, no-spawn and camera
  volumes in `made_cursors.py`, `shell.py`, `buildings.py` and `native_spawns.py`): no volume of the game's maps takes
  a pose from an archetype (257 have one of the map's own, over the cache's 52 maps), so the two readings agree. The
  intro copy's `LocationValue` is a Kismet action's, whose archetype is its class default.
- [ARCHITECTURE.md](../../ARCHITECTURE.md) section 3 (The compiler and the Build) names the reader and when `own` is
  the question instead. Findings register: F-317, and a line under F-108.

Checked: new tests, each failing before the fix (on the size tool branch's code they fail, by the measures in F-317):
[test_native_copy.py](../../tools/bake/tests/test_native_copy.py) `PlacedByTheirArchetypes` (the reader against the
viewer export's pose for six turned pieces, two that save their own, and the landing's soldier points; both sedans'
glass moved on URB_Bar, one as the compiler writes a move and one with no turn, built and read back: the hide boxes,
the copies' turns, tile boxes and columns), [test_building_edits.py](../../tools/bake/tests/test_building_edits.py)
`PlacedByItsArchetype` (the candidate box and the floor rule on URB_PoliceStation),
[test_native_spawns.py](../../tools/bake/tests/test_native_spawns.py) `BarMoved` (the player start's turn),
[test_native_effects.py](../../tools/bake/tests/test_native_effects.py) `CarriedTurnedByItsArchetype` and
[test_prop_state.py](../../tools/bake/tests/test_prop_state.py) `InTheMap` (the sedan's and its glass's tile boxes);
the editor and repo suites, the viewer suite's landing tests, and the full bake suite.

Known gaps: the diagonal carry and `copy_children`' distances take the same reader with no test of their own (no
piece of the maps tried both takes its pose from its archetype and stands on a marked corner); nothing was played in
the game.
