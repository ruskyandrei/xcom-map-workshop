### A model's collision by its mode, and the tiles it fills and covers forecast before a build

The asset library's stage L1c, item 1. A model of the user's assets now collides as its asset's `collision` mode says:

- **The file's own helpers** (`given`): nodes named `UCX_<part>_<n>` (a convex hull) and `UBX_<part>_<n>` (a box)
  are read apart from the drawn nodes by the one model reader ([model_file.py](../../tools/bake/model_file.py)),
  never drawn or counted; one of no volume or that matches no part is named and left out, a turned or skewed box
  becomes a hull with a note, a file of helpers alone is refused, 64 at most.
- **Filled boxes** (`boxes`, what an import now takes when the file gives no helpers): the cells of a 12, 24 or 48
  unit grid (24 unless the asset says `cell`) that a triangle touches, flooded from outside, joined into boxes in a
  stable order and drawn in to the faces they hold. The grid is bounded before it is made and the boxes after (8,000),
  each refusal with both numbers and the remedy; a hollow reached through a narrow opening (`collision-leak`) and a
  passage or doorway the boxes close (`collision-closed`) are reported where they are.
- **A true convex hull** round each part (`hulls`) in place of the 32-direction hull, which sat inside the true one:
  qhull, built up from the farthest corners to 32 where a part needs more, with how far it misses; a flat part has
  none and says so.
- **None.**

Made once in the asset's frame and cached with its geometry ([model_collision.py](../../tools/bake/model_collision.py),
[asset_model.py](../../tools/bake/asset_model.py) `collision`, `ASSET_MODEL_VERSION` 2), then placed under the
placement's signed scale as the mesh is (a mirror swaps a box's ends and turns a hull's faces round), the actor at
scale one ([made_model.py](../../tools/bake/made_model.py) `solids`, `made_collision`).

**The tile forecast** ([model_tiles.py](../../tools/bake/model_tiles.py) `forecast`) runs the Build's own tile
emulation on the placed solids over flat ground: the tiles filled, the cover given each way (low or high), a floor
on top with Floor on, and the free tiles beside a filled one that get no cover because a side ends 32 to 56 units into
its tile (F-318). The compiler warns `cover-gap` on a placed model from it ([model_edits.py](../../tools/editor/model_edits.py));
the asset store's import takes `given` or `boxes` ([asset_store.py](../../tools/viewer/asset_store.py) `import_collision`,
`cell` in the record); contracts sections 24 and 26.3 ([editor-contracts.md](../../research/editor-contracts.md)); F-530.

**For agents.** `mapmaker asset show <id>` reports `data.collision` (mode, cell, pieces, leaks, closed spaces) and
`data.tiles` (one placement at its pivot on a tile corner), `mapmaker asset check <id>` warns of a closed passage and a
cover gap in place of the old "collision check skipped", and `mapmaker check project <key>` gains a `models` part that
forecasts each placement where it stands ([asset_commands.py](../../tools/mapmaking/asset_commands.py),
[project_checks.py](../../tools/mapmaking/project_checks.py) `check_models`, the skill's
[models page](../../tools/mapmaking/skill/references/models.md)).

**Checked** by [test_model_collision.py](../../tools/bake/tests/test_model_collision.py) (a box made exact at every
cell; a doorway kept at 12 and 24 and closed at 48 with its report; a leak through a hole; a thin sheet; the grid's and
the boxes' bounds at the limit and one over; exact, built-up and flat hulls; hulls facing out under mirrors and uneven
scales; helpers given, turned, skewed, degenerate, unmatched, 64 taken and 65 refused; the forecast of a flat-topped
block with Floor off and on, two grid offsets, a fractional turn and an eighth turn, a mirror, an uneven scale, a
doorway, a thin sheet in a tile and on a tile line, an arch and an overhang), the compiler's
[test_compiler_model.py](../../tools/editor/tests/test_compiler_model.py), the map maker's
[test_asset_commands.py](../../tools/mapmaking/tests/test_asset_commands.py) and
[test_placed_models.py](../../tools/mapmaking/tests/test_placed_models.py), with fixtures made in code
([shared_fixtures.py](../../tools/tests/shared_fixtures.py) `parts_model`), and on a real model offline (F-530).

**Gaps.** Not played: the game's own tiles for filled boxes are the next game run's. The editor's page does not draw
the collision or the forecast yet (a later stage). An asset's mode and cell are set by its record; the command that sets
them comes with this stage's map maker item.
