### A model's slots built on their bases: cut-outs, glass, a lighter opaque base and backs (switched on by a game run)

The Build can now write a placed model's slot on the base that draws it: a cut-out (glTF `MASK`) on `PROP_DifOpc_Nrm`
with a DXT5 colour whose alpha is cut at the file's cutoff, or on `PROP_Objects` by its packed mask's alpha; glass
(`BLEND`) on `PROP_Glass` with one tint colour (its picture and opacity are lost: the master's program reads neither);
an opaque slot on `PROP_DifEms_Nrm` where its record asks it (no packed mask; glow by the colour's alpha); and a
double-sided slot's backs, its faces turned round in a part of their own so their light charts are their own. Each is
written by the recipe (`material_recipe`) or by the control's copy, as `material_bases` names, and each is offered
only once the game run EXP-196 passes it: until then a slot of those kinds is built opaque on the control's base, as
before, with a warning that names the base it would be built on.

- [`material_bases.py`](../../tools/bake/material_bases.py): `state` (the table in the geometry cache's key), the
  trial switch `TRYING` and `XMW_TRY_BASES`.
- [`model_writer.py`](../../tools/bake/model_writer.py): `slot_plans`, each slot by its plan's route and base, DXT5
  textures where its base reads an alpha, the recipe's master found in the map (`_recipe`), a request's `build.slots`
  checked; [`model_edits.py`](../../tools/editor/model_edits.py) `slot_plans` writes them (left out where every slot is
  as before, so those requests are unchanged).
- [`asset_model.py`](../../tools/bake/asset_model.py): `with_backs`, the geometry's `back`, `ASSET_MODEL_VERSION` 5.
- [`asset_store.py`](../../tools/viewer/asset_store.py): a slot may carry `base` (one of `SLOT_BASES`) and `backs`;
  both optional, so an older record reads, builds and stays as it was on disk.
- [`wall_faces.py`](../../tools/bake/wall_faces.py): a recipe's master brought from URB_Bar into another map.
- [Known bugs](../../KNOWN-BUGS.md): KB-108 reworded to what remains until EXP-196.

Checked: [`test_model_bases.py`](../../tools/bake/tests/test_model_bases.py): the plans with the table as it stands
(each alpha kind built opaque, its warning naming the base) and with every base tried; backs turned round, facing away,
in their own part, the collision the front's; the cache key following the table; the trial's environment switch; an
older record's bytes unchanged; a request's plans checked; and on the install's URB_Bar a model of five slots built and
read back (each instance's class, parent master, physical material, texture parameters, formats and flags; the cut-out's
first mip decoded with its bars kept past 1/3; five sections, the sheet's with its backs). `run_tests.py bake editor
viewer -k model -k asset -k material -k wall_faces -k slot`.

How a user and an agent see it: the compile's notes and warnings for each slot, and the import's slot rows (built,
base, route, cutoff, backs); `mapmaker asset show` gives them in a later commit of this stage.

Known gaps: nothing of it is offered until EXP-196; a map other than URB_Bar gets a recipe's master through the
staging, read back offline only in that run's trial.
