### A model's weight counts its slots' bases: DXT5 textures, recipe instances, backs and a brought master

The forecast and the Build's measured table weigh a model's slots as the Build now writes them: a cut-out's or a
glowing lamp's colour as DXT5 (twice DXT1's bytes), an instance written by the recipe at its own length (from 324
bytes on `PROP_Glass` to 792 on `PROP_DifEms_Nrm`; the control's copy stays 760), a slot's backs among its mesh's
triangles, and a base's master that the Build brings into a map other than URB_Bar for a recipe's instance: the master,
its expressions, the textures they name and its physical material, counted once a map with the first asset that needs
it. The measured table counts a master only where the map the project was made on lacked it; the forecast counts it
for a map other than URB_Bar as if the map held nothing of it (at most).

- [`model_weight.py`](../../tools/bake/model_weight.py): `master_rows`, `measure(package, fixture, source)`,
  `WEIGHT_VERSION` 3; [`build.py`](../../tools/editor/build.py) passes the map the project was made on.
- [`asset_weight.py`](../../tools/viewer/asset_weight.py): each slot's plan in the textures and instances
  (`_plans`, `_recipe_bytes`), `ControlData` (the control's data and the map it was read from: what a master is weighed
  by), the bases' table in its kept forecasts' code.
- [`material_bases.py`](../../tools/bake/material_bases.py): each master's count of texture GUIDs (`guids`) and
  `recipe_length`.

Checked: on the install's URB_Bar, the bases model's forecast against its build's measured table, textures and
instances byte for byte and the meshes within a tenth; a brought master's rows (the master, its expressions, its
textures, PM_Glass) and the measured table counting it once against a map that holds none
([`test_model_bases.py`](../../tools/bake/tests/test_model_bases.py)); the forecast's DXT5 textures, recipe lengths
and masters counted once a document for a map other than URB_Bar
([`test_asset_weight.py`](../../tools/viewer/tests/test_asset_weight.py)); `run_tests.py viewer bake mapmaking -k weight
-k Weight -k model_bases`.

How a user and an agent see it: the Build options and result windows' weight box, the asset view's Weight, `mapmaker
asset show`'s weight; the build log's line.

Known gaps: the forecast does not read the destination map, so a master the map already holds is still counted there.
