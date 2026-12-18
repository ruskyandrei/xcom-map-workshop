### Change lists add a model and set its asset or scale

`mapmaker patch apply` takes two more operations (the asset library plan, 22.3): `model` adds a model of the
workspace's assets (`asset`, `at`, `deg`, `scale`, `flags`, `ref`), made as a generator's `d.model` makes it, and
`model-set` sets a placed model's asset (another of the workspace's, at its current revision) or its scale (null: the
asset's size alone), keeping its place, turn, flags, id and groups. Both are refused as the generator is (`model-refused`:
an unknown id names the ids the workspace has; a scale the compiler's rule refuses), `model-set` on anything but a
model is `not-model`. Moving, turning, flags and deleting work on a model as on any made piece; `resize` points at
`model-set`, and a model takes no durability (it has no hit points).

- [change_lists.py](../../tools/mapmaking/change_lists.py) `model`, `model-set`;
  [change_things.py](../../tools/mapmaking/change_things.py) `op_model`, `op_model_set`, the made-numbers refusal naming
  `model-set` for a model; [change_ops.py](../../tools/mapmaking/change_ops.py) `Edit(assets=...)` handed to its
  document helpers, `resize`'s refusal; [project_edits.py](../../tools/mapmaking/project_edits.py) gives the
  workspace's assets (`model_assets.Assets.of`). A model is not one of `MADE_KINDS`: it has no free numbers.

Checked: [test_project_edits.py](../../tools/mapmaking/tests/test_project_edits.py)
`test_each_operation_valid_and_invalid` holds both operations (a valid change and its refusal on a fetched depot);
[test_placed_models.py](../../tools/mapmaking/tests/test_placed_models.py) `ChangeLists` (add, set asset and scale,
move, turn, flags, scale back to the asset's own, delete; each refusal leaves the saved copy byte for byte);
`run_tests.py mapmaking -k test_placed_models -k test_project_edits -k test_change_lists`.

Known gaps: `model-set` names the asset's current revision whether or not the asset changed (the revision last seen,
which the Build reads only as a note).

Agent use: `mapmaker patch apply --help` lists both operations with their fields; `mapmaker asset list` gives the ids.
