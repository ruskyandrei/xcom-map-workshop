### A model's wreck brings its slots' bases to the map

Fixes KB-171. The Build's staging brings the masters a breaking model's wreck needs, as it brings the intact model's,
into a map that lacks them. [wall_faces.py](../../tools/bake/wall_faces.py) `skin_donors` now reads the wreck's slot
plans under `build.breaks.wreck` alongside the model's own, each master once.

Checked by [test_wreck_bases.py](../../tools/bake/tests/test_wreck_bases.py). An opaque crate breaks into a wreck with
a cut-out slot on PROP_DifOpc_Nrm, using the compiler's slot plans. Its staging and Build ran on the install's
LSupplyShip_RockyGorge, which holds neither that master nor the control. Before the fix the Build stopped: "the map
holds no GEN_MaterialParents.Master_Materials.PROP_DifOpc_Nrm". Now the staging brings the master. The wreck's
instance in the written map is a child of it, and the crate's is not. The `wall_faces` tests and the model and
breaking Build tests pass.

Agent use: there is no new command. `mapmaker build <key>` of such a project on a map without the base now builds.
The project and its records are unchanged, and a model without a wreck stages the same masters as before.
