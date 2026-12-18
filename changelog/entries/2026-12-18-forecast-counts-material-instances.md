### What a model adds to a map counts each slot's material instance

The forecast of what a placed model adds to a map (the asset library plan, 10.8; L2a part 3, item 9) now counts each
slot's material instance, the copy of the game's control material the Build writes for it, so the forecast and the
Build's measure agree more closely.

- [asset_weight.py](../../tools/viewer/asset_weight.py): `instance_bytes(game)` reads the control's data once a process
  (`material_control.resolve`'s ArcadeMachine of URB_Bar on the install), and `forecast`, `forecast_box` and
  `asset_box` take it as `instance`: one `material` export a slot, as long as the control (as
  `material_make.instance_data` keeps it), named as `model_writer` names it. Without an install the instances are left
  out and `counted.left` says so. The server passes its install's
  ([viewer.py](../../tools/viewer/viewer.py) `control_instance`: the weight box, the asset view's Weight, an agent's
  listing); the map maker the workspace's ([model_forecast.py](../../tools/mapmaking/model_forecast.py),
  [asset_commands.py](../../tools/mapmaking/asset_commands.py) `mapmaker asset show`, whose note now names the material
  instances, and [asset_transfers.py](../../tools/mapmaking/asset_transfers.py) for an offer's weight).
- Contracts section 27b's line on materials and the new section 27d; [ARCHITECTURE.md](../../ARCHITECTURE.md)'s weight row.

Checked: [test_placed_models.py](../../tools/mapmaking/tests/test_placed_models.py) `Weight` (a forecast without an
install leaves the instances out and says so; with the control's data each slot's instance is as long as it and the
memory grows by that); `BuiltEndToEnd` (pre-release: a real quick build of the fixture model) now holds the forecast's
material part equal to the measured one and the totals within 1/25 of the measure (`AGREE`, from 1/10): the run came
within 3.2% on disk and 1.8% in memory, the rest being the mesh. `run_tests.py mapmaking -k test_placed_models -k
test_asset_commands`, and `XCOM_PRE_RELEASE_TESTS=1 run_tests.py mapmaking -k BuiltEndToEnd`.

Known gaps: the forecast's mesh is still a few hundred bytes from the built one (the Build's own mesh export).

Agent use: `mapmaker asset show <id>` (its `forecast` note and `data.forecast.counted.instances`); the editor's weight
box and the asset view's Weight show the same totals.
