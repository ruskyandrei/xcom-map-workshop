### A placed model's tile forecast counts the tiles the game counts, a unit under the editor's grid

Beside a mirrored wreck the forecast gave high cover on a tile the game gave none (KB-135, EXP-194). Traced offline
(F-893): the game counts its tiles from a unit under the level volume's grid on every axis (the export's
`tileGrid.tiles`), and the model forecasts in a map counted from the level volume's corner. The cover sweep reaches a
unit to each side of a tile's middle line, and the mirrored wreck's block stood 0.5 units inside the editor's middle
line and 1.5 units off the game's: met from one, missed from the other. On the game's grid the forecast gives that
tile no cover and the next one's +Y low, as the soldiers read, and EXP-198's mirrored wreck's tile that read one high
side more than the forecast now reads as the game did.

- [model_edits.py](../../tools/editor/model_edits.py) `game_tiles` (the compiler's
  [tile_corner](../../tools/editor/compiler_tables.py)): the compiler's `cover-gap` forecast of a placed model and its
  wreck's `model-wreck-tiles` ([model_breaking.py](../../tools/editor/model_breaking.py)) count from it.
- [project_checks.py](../../tools/mapmaking/project_checks.py) `check_models` takes the corner, `mapmaker check
  project` passes [game_scene.py](../../tools/mapmaking/game_scene.py)'s new `Scene.tiles` (the export's, or a unit
  under its origin for an export that names none).
- [model_tiles.py](../../tools/bake/model_tiles.py)'s notes and the contracts'
  ([editor-contracts.md](../../research/editor-contracts.md), the forecast) say so. The asset view's and `mapmaker
  asset show`'s forecast of one placement on a tile corner keeps its own corner.

KB-135 is fixed and taken out of [KNOWN-BUGS.md](../../KNOWN-BUGS.md); F-715, F-721 and F-623 point to F-893 in the
[findings register](../../research/findings-register.md).

Checked with the editor suite's `test_compiler_model` (a cover gap's tiles are the game's middles) and the map maker's
`test_placed_models` (the check's), both failing before the fix, and the editor and map maker suites' model, break and
cover tests. The two trials' forecasts were run again offline on both grids against the runs' readings.

Agent use: through the existing interface, `mapmaker compile` (its `cover-gap` and `model-wreck-tiles`) and `mapmaker
check project` (`models`), whose tiles now name the game's middles.
