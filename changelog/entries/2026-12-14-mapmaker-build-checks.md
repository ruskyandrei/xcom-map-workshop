### Map maker: checks of the built map, its weight, and the shape tools as commands

- [build_checks.py](../../tools/mapmaking/build_checks.py): `check build <key>` (or `--prefab <name>` on a prefab
  test) reads the built package's tiles and links: building floors' lists, what is reached from the ground, ladders
  that climb, destinations, the stored starting links against rebuilt ones, tiles filled. It keeps the tiles as text
  and its report in the run.
- [weight_checks.py](../../tools/mapmaking/weight_checks.py): `check light <key> <mesh>` sets a piece's lighting
  in the build against the game's own copies of that mesh; `check size <key>` says what makes the build heavy
  (lightmaps inside the map, the heaviest meshes, textures and sounds) against the Build's report; `sources lightest
  <key>` finds the lightest placing of each copied piece among the prepared maps, and `--apply` writes those choices
  into the map's sources and nothing else.
- [shape_commands.py](../../tools/mapmaking/shape_commands.py): `shapes check`, `shapes kit` and `shapes kit-land`
  run the shape tools with the workspace's settings, their own options passed through; a test fails when a tool
  gains an option its command lacks.
- Tests: [test_build_checks.py](../../tools/mapmaking/tests/test_build_checks.py),
  [test_weight_checks.py](../../tools/mapmaking/tests/test_weight_checks.py),
  [test_shape_commands.py](../../tools/mapmaking/tests/test_shape_commands.py) (48).

Checked: the tests, and by hand on a real quick build with faults laid on purpose (a ladder to nothing: an error; a
deck nothing reaches: a warning) and on a prefab test.

Known gaps: `check light` was tried on a quick build only, where it says the light is not baked; its findings on a
baked build are tested on made-up packages alone.
