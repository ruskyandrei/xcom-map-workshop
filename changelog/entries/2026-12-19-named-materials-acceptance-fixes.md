### Two faults the map maker's run through named materials found: the faces check and a package's staleness

Running the second half of stage M2's acceptance flow for real, from a fresh scratch workspace on its own test server
(`mapmaker init`, `new`, a generator with `materials=` on walls, a floor and ground, `generate`, `check project`,
`inspect`, `needs`, `build --quick`, `check size`, `patch apply` with the `material` operation), found two faults:

- **`check project` stopped in its faces part** (`part-failed`, `KeyError: 'look'`) on a wall whose face holds an
  entry (`{base?, surface?, band?}`): it read every dict as `{look, side}`. It reads the face's base now, and a face
  that names materials shows them (its band's, then its surface's) where it said the look's
  ([project_checks.py](../../tools/mapmaking/project_checks.py) `Wall`).
- **Every build that brought a named material was called stale at once** (`stale-materials`, "came from ..., which
  is gone since the build"): a package's manifest names the install by its placeholder (`<install>\...`, folder_scrub),
  which the check tried to open as it was. It reads the file in the install the game setting names now, and judges
  nothing where none is set ([asset_pins.py](../../tools/viewer/asset_pins.py) `material_changes`, `build_changes`'
  `game`; the map maker passes its workspace's: [map_runs.py](../../tools/mapmaking/map_runs.py) `assets_changed`).

Checked: [test_named_materials.py](../../tools/mapmaking/tests/test_named_materials.py) `Faces`,
[test_build_materials.py](../../tools/editor/tests/test_build_materials.py) (the placeholder read in a made-up
install, and not judged with none); `run_tests.py mapmaking -k test_named_materials -k test_project_checks -k
test_map_runs`, `viewer -k asset_pins -k test_builds`, `editor -k test_build_materials`; then the run again:
`check project` warns only of the refused material and lists the faces to judge, `check size` weighs the six
materials brought (52 objects, 0.1 MB).

Known gaps: the faces part lists a face's named material even where the Build leaves it off (refused); it is a list
to judge by eye, and the materials part warns of the refusal beside it.

Agent use: `mapmaker check project <key>` and `mapmaker check size <key>` on a map with named materials.
