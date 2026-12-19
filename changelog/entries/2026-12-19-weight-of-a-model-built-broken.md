### The weight forecast counts a model built broken as its wreck alone, as the Build makes it

The weight box's forecast counted a placement built broken (`state: 'destroyed'`) as a placement of its whole model,
with its wreck's swap besides (KB-138, F-769), where the Build writes the wreck alone under the model's offset with a
lightmap of its own. It now reads each placement's state:

- [asset_weight.py](../../tools/viewer/asset_weight.py): `placements` gives each placement's built-broken state;
  `forecast_box` counts one built broken as a placement of its asset's wreck, that wreck's variant under the asset's
  `wreckOffset` at its scale (`_mesh_exports` takes the offset, [model_wrecks.py](../../tools/bake/model_wrecks.py)'s
  variant and geometry), its light the last package's where it was built broken there under the same offset; its
  whole model is not counted for it and plays nothing; a model that leaves nothing, built broken, adds nothing.
- A breaking whole model's wreck is counted as the swap the Build writes (`_W<n>`, under the offset), a mesh apart
  from the wreck's own variant, where it was counted as the wreck's plain variant before.
- The contracts' forecast ([editor-contracts.md](../../research/editor-contracts.md), the asset weight's section)
  say so; F-769 in the [findings register](../../research/findings-register.md).

KB-138 is fixed and taken out of [KNOWN-BUGS.md](../../KNOWN-BUGS.md).

Checked with the viewer suite's `test_asset_weight` (a placement built broken alone, beside a whole one, its light
from the last package and not under another offset, nothing where the asset leaves nothing) and the editor suite's
`test_compiler_model_breaks` (a Build of one built broken and one whole on URB_Bar: the forecast's meshes as the
measure's by count, within a tenth by bytes), both failing before the fix. Read on stage D1's trial map too: meshes by
count and light the same as the Build's measure. Gap: a picture two assets share by content (a flat normal map, say)
is written once by the Build and counted for each asset by the forecast.

Agent use: no `mapmaker` command gives a project's forecast box (it is the editor's Build options window, `POST
/assets/weight`); an agent reads what a build added with `mapmaker check size <key>`, which was right before and is
unchanged, and one asset's figures with `mapmaker asset show <id>`, which counts one placement and has no state.
