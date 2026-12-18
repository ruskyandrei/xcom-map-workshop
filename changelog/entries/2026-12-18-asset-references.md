### One rule for references to the user's assets and for a model's two scales

[asset_refs.py](../../tools/viewer/asset_refs.py) holds what a reference and a scale may be (the asset library
plan, sections 3 and 7.1), for the store now and for the compiler, the prefabs' check and the page when they learn the
made kind `model` (the next stage): `reference_problem(value, field)` takes `{asset: "<id>", revision: n}` (an id is a
folder's name: lower-case letters, digits and hyphens, never a device's name Windows keeps) and, in a material's field
alone, `{game: "Package.Group.Name"}`, and nothing beside them; `size_problem` the asset's one size factor, 0.01 to
100; `scale_problem` a placement's three signed factors, each 0.01 to 100 in size; `id_problem` an asset's id. Each
gives None or a code with the words a user reads. Its page twin, [asset_refs.js](../../tools/viewer/web/asset_refs.js)
(pure; nothing imports it yet), passes the same cases, [asset_ref_cases.json](../../tools/viewer/tests/asset_ref_cases.json),
in [shared_cases_test.mjs](../../tools/viewer/tests/shared_cases_test.mjs).

No project or prefab schema changes, and the made kind `model` is registered nowhere yet.

- Checked with [test_asset_refs.py](../../tools/viewer/tests/test_asset_refs.py) and the node suite's shared cases
  (58 cases between them: ids at 1 and 64 characters and one over, a device's name, revisions 0, a half and past
  the highest, a resolved path beside a reference, the proof's `custom` skin, game paths of one to five names,
  sizes and scales at their bounds and past them).
- Agent use: none yet. The next stage's `Doc.model` and change-list operations will be held to this rule, as the
  compiler's check will.
