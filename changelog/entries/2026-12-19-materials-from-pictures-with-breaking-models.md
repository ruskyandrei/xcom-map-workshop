### Materials made from pictures and models that break, together

Stage L4a's materials made from pictures were merged with stage B1's models that break. Where the two met, both
behaviours are kept, and a breaking model's wreck takes part in the materials as the whole model does:

- the capture ([asset_pins.py](../../tools/viewer/asset_pins.py)) takes a model, the wreck it leaves and the materials
  either one's slots name, once each, from one queue;
- the compiler ([model_breaking.py](../../tools/editor/model_breaking.py)) builds a wreck's slots bound to a material
  from pictures from it, as the whole model's are; the Build brings the base's master for them too
  ([custom_materials.py](../../tools/bake/custom_materials.py));
- bundles ([asset_bundles.py](../../tools/viewer/asset_bundles.py)) carry a model's wreck before it and the materials
  of both; an import ([asset_exchange.py](../../tools/viewer/asset_exchange.py)) writes the materials first, then the
  wrecks, then the models, each reference (slot, wreck, prefab zone) pointed where its asset ends up; the placeholder
  "a bundle does not carry yet" row B1 gave a slot's material is gone, since a bundle now carries it;
- the weight box ([asset_weight.py](../../tools/viewer/asset_weight.py),
  [material_weight.py](../../tools/viewer/material_weight.py)) counts the materials a wreck's slots name;
  `model_weight.WEIGHT_VERSION` is 5 (4 was B1's wreck and effects; 5 the materials' own rows);
- an offer of a material names no wreck; `mapmaker asset set` takes both stages' options; `check project` runs the
  breaking models' checks and the materials' checks.

The contracts' section 26.8 says what a wreck's bound slot is built as.

**How it was checked**: an exchange test of a prefab placing a breaking model whose slot names one material and
whose wreck's slot names another, into a clean library and on keep both (`test_asset_exchange.py`); a compile test of
the capture and both requests, and a real build on the install's URB_Bar of a wreck bound to a material, read back
(the instance on PROP_Objects after the model's own slot) and weighed measured and forecast
(`test_compiler_model_breaks.py`); both stages' tests by name and the suites whole.

**Agents**: no new command; `mapmaker asset set <wreck> --material <slot>=<id>` binds a wreck's slot as any model's,
and `mapmaker check size` shows the material's row.
