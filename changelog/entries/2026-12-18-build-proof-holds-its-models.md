### The map maker's proof of a build holds the models it was built with

The map maker's own judgement that a build still matches its project (contracts section 23) now compares the
models the build captured, its manifest's pinned table, with the workspace's assets (the asset library plan, 4.4 item
4 and 22.4), by the editor's own call, `asset_pins.build_changes`.

- [map_runs.py](../../tools/mapmaking/map_runs.py) `prove` (every check of a build: `check size`, `check cover`,
  `check play`, `check light` through `project_checks.BuiltRun`): a model edited, deleted or restored since the build
  makes it stale, a conflict of code `stale-assets` naming the asset and what changed, with the build that makes a
  fresh one; `assets_changed` is that one comparison. `mapmaker build` says the models it was built with (`data.assets`,
  each id, revision and digest; an `assets` note) and warns when one changed while it built; `mapmaker runs` marks no
  build current whose models changed since (`assetsChanged` on its row, its words in the newest build's line).

Checked: [test_placed_models.py](../../tools/mapmaking/tests/test_placed_models.py) `Proof` (a build's pinned table
of a fixture model proves; the asset saved again at another size makes the proof a `stale-assets` conflict naming it;
a build of no model compares nothing); `run_tests.py mapmaking -k test_placed_models -k test_map_runs -k
test_project_checks`.

Known gaps: none here; the end-to-end test of placed models builds a map and sees the proof go stale.

Agent use: any `mapmaker check ...` of a build answers `stale-assets` with the build to run; `mapmaker runs <key>`
says which build is current.
