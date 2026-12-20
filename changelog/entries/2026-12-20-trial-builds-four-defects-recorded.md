### The trial builds for the last game run: four defects recorded, with failing tests

No tool changed. A trial map made through `mapmaker` as an agent would (a New map, its models made by a script,
baked and compressed) holds what the review's fixes left for the game, and the closing test map was rebuilt with the
same code. Read offline, they showed four defects, left for a later stage and recorded:

- A deck model drawn with its legs brings no cursor floors, and a top on separate posts fails `check project` as
  floating: [KB-204](../../KNOWN-BUGS.md), findings F-980 and F-981.
- `check build`'s `flat-not-listed` advice for a model names `extra=`, which `d.model` does not take: finding F-982,
  no known-bug id yet (the stage had two).
- `mapmaker doctor` fails on the build queue's lock its own running server holds: [KB-205](../../KNOWN-BUGS.md),
  finding F-983.

The [findings register](../../research/findings-register.md) has the four under "The trial builds for the last game
run (stage T7)", with what was read back from the trial's package. Each has a test that fails today, marked
`unittest.expectedFailure` so the suites stay green: whoever fixes the defect takes the mark off, and an unexpected
success fails its suite meanwhile.
[test_made_cursors.py](../../tools/bake/tests/test_made_cursors.py)
`test_a_deck_model_drawn_with_its_legs_brings_floors_under_its_top`,
[test_placed_models.py](../../tools/mapmaking/tests/test_placed_models.py) `test_a_top_on_thin_posts_stands`,
[test_build_checks.py](../../tools/mapmaking/tests/test_build_checks.py)
`test_a_flat_model_not_listed_is_told_its_own_argument`,
[test_workspace_doctor.py](../../tools/mapmaking/tests/test_workspace_doctor.py)
`test_the_build_queue_lock_its_own_server_holds_is_not_unreadable` (Windows only).

Checked: each test run with its mark taken off fails on its assertion (no floor over the legged deck; the `floats`
error; the advice without `hides=True`; the lock file listed unreadable), and with it the suites pass.

Agent use: nothing an agent runs or reads changed. The defects' workarounds are in the known bug register; the
shipped skill's models page still says any colliding model with its Floor on gives the cursor a floor on its top,
which KB-204's fix should make true or the page should qualify.
