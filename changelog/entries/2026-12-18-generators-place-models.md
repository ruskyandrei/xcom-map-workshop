### Generators place models of the workspace's assets

A map's generator places a model of the workspace's own assets with `d.model(asset, x, y, z, deg=0, scale=None,
tag=None, flags=None)`, and a prefab's with `p.model(...)` (the asset library plan, 22.3), beside `d.shell` and
`p.shell`.

- [model_assets.py](../../tools/mapmaking/model_assets.py) `Assets`: the workspace's models as the map maker reads them
  (its assets folder and cache, as its server reads them): `request` makes a model's `generated` at the asset's
  current revision and checks it by the compiler's own rule (`asset_refs.model_problem`) and against the store (an
  unknown id is refused naming the ids the workspace has, and `mapmaker asset import`); `box` the asset's box at the
  placement's scale, a negative one mirrored; `hint` the copy the record names in `from`, the compiler's own donor rule
  (`model_donor.choose`) on the map the generator runs on, a hint only, since the compiler chooses again at each
  compile; `refused_fields` the fields a model never carries, from the compiler's list.
- [map_doc.py](../../tools/mapmaking/map_doc.py) `Doc.model` and [prefab_doc.py](../../tools/mapmaking/prefab_doc.py)
  `Prefab.model`: the record as contracts section 26 has it (`id` on a project's, none on a prefab's, `from`,
  `components`, place, turn, optional flags, `generated`); its box goes to the checks as a made piece's does. A prefab
  lists no donor map because of a model.
- [map_generator.py](../../tools/mapmaking/map_generator.py) `Context.assets`, which `ctx.prefab` hands on;
  [generator_api.py](../../tools/mapmaking/generator_api.py) lists it among ctx's values.

Checked: [test_placed_models.py](../../tools/mapmaking/tests/test_placed_models.py) `Generators` (a record the server
and the prefab check take, its box at a turn and a mirroring scale, the refusals: an unknown id, a bad scale, a name
for an id, no assets, a map with no plain piece; the compiler compiles the record with a capture of the store; a
prefab names no map for it; `mapmaker api model` lists both); `run_tests.py mapmaking -k test_placed_models -k
test_map_doc -k test_prefab_doc -k test_generator_api -k test_map_generator`.

Known gaps: none here; change lists, checks and the skill follow in later entries.

Agent use: `mapmaker api model` gives both signatures and what each checks; `mapmaker asset list` gives the ids a
generator names; a refusal stops `mapmaker generate` with its reason.
