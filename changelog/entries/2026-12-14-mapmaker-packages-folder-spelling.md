### Map maker and shape tools: the packages folder's one spelling

- [build_checks.py](../../tools/mapmaking/build_checks.py), [project_checks.py](../../tools/mapmaking/project_checks.py)
  and [geometry.py](../../tools/shapes/geometry.py) take the game's packages folder name from the settings, as the
  rest of what ships does. The `viewer` suite's rule test names any shipped file that spells it, and these three
  joined the shipped files with the map maker.

Checked: every suite (`python -B tools/run_tests.py`) passed but that one test; with the change, that test, the
shapes and mapmaking tests of the three files, and `mapmaker check build` on the freight yard's real build.
