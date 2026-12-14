### Map maker: the checks of a saved project, its cover and how it plays

- [project_checks.py](../../tools/mapmaking/project_checks.py): `check project <key>` reads the saved project alone:
  pieces on one tile, pieces that float, a door with a closed tile beside it, pieces and cover blocks off the grid,
  a block over a breakable piece and not grouped with it, groups, wall faces, what the clear left.
- [cover_checks.py](../../tools/mapmaking/cover_checks.py): `check cover <key>` audits the newest build by the
  game's own tile passes (a side that reads no cover with the step that stopped it, a high block whose side reads
  low, blocks off the tile lines, blocks not grouped with their piece); `cover map` draws each level's cover and
  says how far the farthest open tile is from any; `cover why` explains one tile's cover each way, naming pieces.
- [play_checks_map.py](../../tools/mapmaking/play_checks_map.py): `check play <key>` holds the build to what the
  generator declared (rooms, doors, routes both ways and across levels, sight lines at real floor heights,
  clearances) and always checks the landing: every soldier spot on a destination, and what is not reached from it
  and back. A missing link is an error with its reason; drawn geometry in a soldier's way is a thing to judge.
- A check that could not run is an error or a refusal, never a pass; a build replaced since its run is refused as
  stale. Each check writes its report into the run.
- Tests: [test_project_checks.py](../../tools/mapmaking/tests/test_project_checks.py),
  [test_cover_checks.py](../../tools/mapmaking/tests/test_cover_checks.py),
  [test_play_checks_map.py](../../tools/mapmaking/tests/test_play_checks_map.py) (69, on builds made up through the
  game's own tile and link steps; one class on a real quick build runs with the install checks).
- [buildings.md](../../tools/mapmaking/skill/references/buildings.md) says which check answers what.

Checked: the tests, and by hand on a real quick build of a small yard, sound and then broken on purpose: each fault
(two crates on a tile, a floating crate, a blocked door, a block off the grid and ungrouped, a room cut off) was
named by the check meant for it.

Known gaps: sight is a straight line at fixed eye heights, not the battle's own; which way a piece faces is not
checked; a storey is not walked from the project alone.
