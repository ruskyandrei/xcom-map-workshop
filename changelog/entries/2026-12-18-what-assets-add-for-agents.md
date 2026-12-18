### The map maker says what placed models add to a map

An agent sees what the workspace's models add to a map in disk and in the game's memory twice (the asset library
plan, 10.8 and 22.5): before a build, for one placement of an asset, and after it, for the map as built.

- [weight_checks.py](../../tools/mapmaking/weight_checks.py) `mapmaker check size <key>` gains "Your assets"
  (`asset_part`, `asset_lines`; `data.assets` in its JSON and its kept report), read from the build's manifest
  (`assetWeight`, contracts section 26.2) and never worked out a second time: each asset's placements (the manifest's
  `models` rows), meshes, textures, materials, its bytes on disk and in memory, their share of the package, and the
  totals. A build that places models but whose manifest has no weight of them is said (`assets-unweighed`).
- [model_forecast.py](../../tools/mapmaking/model_forecast.py) `forecast` and
  [asset_commands.py](../../tools/mapmaking/asset_commands.py) `mapmaker asset show <id>`: one placement at the asset's
  own size, weighed by the Build's own count (`model_weight.weigh`) over the exports its own writers make before any
  build: the mesh (`made_model.build`, `gen_mesh.write`), its collision (`frac_walls.body_setup_boxes`) and each
  slot's textures (`material_make`'s mips, kept in the cache's materials/custom as a Build keeps them). The answer
  says what it leaves out, which only a build has: each slot's material instance (a few hundred bytes) and each
  placement's own light. `data.forecast` holds the table and what was counted.

Checked: [test_placed_models.py](../../tools/mapmaking/tests/test_placed_models.py) `Weight` (the size part read
from a manifest, its words, a build of an earlier editor; the forecast of a fixture model: one mesh with its
collision and three textures, memory over disk); `mapmaker asset show` in
[test_asset_commands.py](../../tools/mapmaking/tests/test_asset_commands.py) still answers; `run_tests.py mapmaking -k
test_placed_models -k test_asset_commands -k test_weight`.

Known gaps: the forecast is of one placement at the asset's own size; a placement at another scale is another mesh
(the build's figure counts it).

Agent use: `mapmaker asset show <id>` (its `forecast` note and data), `mapmaker check size <key>` after a build
(its "Your assets" lines, `data.assets`).
