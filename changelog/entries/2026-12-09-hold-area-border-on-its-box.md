### A resized hold area's border drawn on its box in the game, and a mission-only project built again

A data recovery's hold area that the project resizes now shows its border in the game on the box the editor shows.
Before, the border came out the stretch times too large and off the box (F-365). A project whose only change to the
map itself is its Skyranger hidden after the landing builds again.

- **The stretch on the brush component** ([native_copy.py](../../tools/bake/native_copy.py) `stretch_brush`,
  [stream_copy.py](../../tools/bake/stream_copy.py) `box_volume`): a capture volume is stretched over its box by its
  brush component's `Scale3D`, its actor unscaled, as the game's own hold areas are. The game draws the border with a
  component of the actor sized from the brush's world bounds, so a stretch on the actor's DrawScale3D was taken twice
  by the border. Trigger and no-spawn volumes keep the stretch on DrawScale3D.
- **The readers** take a brush component's scale: `native_copy.volume_scale` and `brush_box`, and the exporter's
  `volume_bounds` ([scene_metadata.py](../../tools/viewer/scene_metadata.py)). No map of the game saves one, so no
  export changes.
- **The copy tool's "nothing to do" check** (`native_copy.BuildState.has_edit`): it counts the Skyranger taken out or
  put somewhere, as the Build's own check does. A project whose only edits were to a mission's level (a hold area
  resized) and the Skyranger hidden after the landing stopped with "give --copy, --copies".
- [EXP-135](../../research/experiments/EXP-135-stretched-hold-area-border.md) and its project
  ([exp135_project.py](../../tools/editor/examples/exp135_project.py)); the findings register's F-365, and F-364 for
  the capture points' models, first committed as F-363, a number the finding on a piece that closes its tile already
  held.

**Checked:**
- [test_stream_copy.py](../../tools/bake/tests/test_stream_copy.py): a hold area stretched over its box writes its
  actor unscaled and the stretch on its brush component, reads back as the box, and the border modelled from the
  game's code (`game_border`) is the box less 16.
- [test_skyranger.py](../../tools/bake/tests/test_skyranger.py) `SkyrangerAlone`: the Skyranger alone is an edit of
  the map.
- EXP-135's project built, and its written level read back: actor unscaled, brush component stretched 1.29 by 0.67,
  the modelled border x -176 to 656, y -1520 to -1168 (the old way: x -301 to 769, y -1561 to -1326).
- On the tester's museum project, the old way's borders were worked out: y -1936 to 5008 for a box from -1152 to 864,
  and x -192 to 2432 for 480 to 1824.
- The bake, viewer, editor and repo suites passed.

**Played** in EXP-135 on the LWR v3 lab copy (a hidden run, its shots checked): Police Station's first hold area
stretched from 7 by 6 tiles to 9 by 4 drew its border on the box less 16, not where the old way would have; a Sectoid
on a tile of the new box only put it in danger, a soldier walked onto one held it ("Hack Blocked"), and a Sectoid on a
tile of the old box only left it uncontested.

**Gaps:** maps built before keep the wrong border until they are built again.
