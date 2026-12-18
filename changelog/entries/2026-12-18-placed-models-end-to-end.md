### An agent's whole run with a placed model, tested end to end

Two behaviour tests hold the asset library plan's acceptance for the map maker (22): from a fresh workspace with only
the editor's own tools, an agent imports a model, places it from a generator, checks the map, builds it and proves
the build, and is refused clearly where it should be.

- [test_placed_models.py](../../tools/mapmaking/tests/test_placed_models.py) `EndToEnd` (in the mapmaking suite,
  offline: a stand-in server and a made-up game): `mapmaker asset import`, `asset show` and its forecast, a generator
  naming an unknown id refused with the ids the workspace has, `generate` placing two models (one mirrored),
  `check project` boxing both by their asset, `inspect` naming them, `needs` listing the asset and no map for it; the
  asset deleted from the workspace: `check project` names both placements (`model-missing`) and `needs` says how to
  bring it back.
- `BuiltEndToEnd` (with `--pre-release`, on the selected install, a scratch workspace on test port 8793): a New map
  places the model, `compile` and a quick `build` take it from the workspace's assets (the build's `data.assets`),
  `check size` says what it added, `runs` marks the build current; the asset saved again at another size makes
  `check size` a `stale-assets` conflict naming it and `runs` marks the build not current. No game runs.

Checked: `run_tests.py mapmaking -k test_placed_models.EndToEnd`; `run_tests.py mapmaking --pre-release -k
test_placed_models.BuiltEndToEnd` passed on a Long War Rebalance install (about 40 seconds).

Known gaps: none.

Agent use: the tests follow the run the skill's [models.md](../../tools/mapmaking/skill/references/models.md)
describes, command by command.
