### What the user's assets add to a map, forecast before a Build and measured after, worked out in one place

[asset_weight.py](../../tools/viewer/asset_weight.py) now makes both figures (on disk, and memory in the game) as one
box record for every place they are shown:

- **The forecast** of a document as it is (`forecast_box`, `POST /assets/weight`): each placed asset's mesh variant at
  each scale and its textures, made by the Build's own writers and weighed by its rule (kept in the cache, so a second
  ask is quick), each placement's light taken from the project's last package where that placement is the same
  there, the rest left out and counted.
- **The measured box** of a built map (`measured_box`): the manifest's `assetWeight`, never weighed again, with the
  map's own size and the change since the package it replaced. The Build now keeps the replaced package's totals as
  `assetWeightBefore` ([build.py](../../tools/editor/build.py) `last_weight`), and the package summary carries the box
  ([builds.py](../../tools/viewer/builds.py) `asset_weight_of`).
- **One asset's weight** (`asset_box`, `GET /assets/models/<id>/weight.json`) for its card and the asset view: one
  placement at its size, and a placement's light where the project's last package holds one.
- Past `WARN_MEMORY` (64 MiB of memory, provisional until a game run measures what the game holds) the box names the
  heaviest asset and its cheapest remedy. It never blocks a Build.

The shapes are [research/editor-contracts.md](../../research/editor-contracts.md) section 27b.

Checked: `run_tests.py viewer -k test_asset_weight -k test_asset_writes`, `editor -k test_each_kind_of_build_keeps`,
`mapmaking -k test_placed_models` (`mapmaker asset show` unchanged); the map maker's built check now also holds the
forecast and the Build's measure to agree within a tenth (`BuiltEndToEnd.forecast_agrees`, run with `--pre-release`
where an install is set).

Known gaps: the page's boxes come in the next commits; a prefab's forecast takes no light from a prefab test's build.

Agent use: the same routes the page uses; `mapmaker check size` still reads the manifest and `mapmaker asset show`
says what it said.
