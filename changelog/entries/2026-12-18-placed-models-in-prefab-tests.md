### Placed models build in a prefab's test and on any map

The private trial's prefab half (the real model twice on the blank test stage) found that a prefab's model never
reached the stage, and that a map other than URB_Bar lacked the material's control. Fixed:

- **The stage** ([prefab_stage.py](../../tools/editor/prefab_stage.py)): `prepare` takes the assets folder (the
  server's, through [prefab_tests.py](../../tools/viewer/prefab_tests.py)) and captures what the prefab names for the
  stage's size and compile; a model's `from` is a hint no map is read for (no source check, no changed-donor match, its
  hint kept as it is on the stage, whose own plain pieces lend it).
- **The size** ([prefab_bounds.py](../../tools/viewer/prefab_bounds.py)): a model is boxed by its captured geometry
  at its scale, where its actor stands; unknown only with no capture.
- **The control** ([build.py](../../tools/editor/build.py) `transplant`): a build of a placed model on a map other
  than URB_Bar stages the control instance into it (wall_faces.skin_donors), as a made shape's skin of another map is.
- **The compiler** ([model_edits.py](../../tools/editor/model_edits.py)) refuses a durability, state, blasts, partner
  or tint only where one is set: a prefab's pieces carry `partner` and `prefab` as null.

Checked: `run_tests.py editor -k test_compiler_model -k prefab_stage -k test_build`, `viewer -k prefab`; the trial's
quick and baked builds of the stage (8.0 s and 13.1 s).

Known gaps: none new.

Agent use: none changes; a prefab test of a prefab with models now builds them.
