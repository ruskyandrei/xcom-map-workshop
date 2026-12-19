### What a missing asset does, checked end to end, and `check project` names a slot's missing material

A project and a prefab placing a model the library lacks, a model that breaks leaving a wreck it lacks, a model whose
slot is bound to a material from pictures deleted since, and a made wall whose face names one it lacks, are now held
together by [test_missing_assets.py](../../tools/editor/tests/test_missing_assets.py): they save and open with every
reference as it was; the page is told what to draw (the model's 404 with code `missing`, the wreck view's freed
tiles, the slot drawn in the file's own with the record's approximation naming the material, the zone left to its
look in the zones' answer); the compile leaves the model out (`model-missing`, restore it) and warns of the other
three (`model-wreck-missing`, `model-slot-material-missing`, `custom-material-missing`), the Build's generators making
the rest; and once the assets are back under their ids (two imported, one restored from the deleted ones, one made
again), the same documents build all of them with no edit, the build made before is stale naming each one that came
back, and the new one is current.

`mapmaker check project` did not name a placed model's slot bound to a material the workspace lacks: the compile
warned, the check said nothing. Its `models` part now warns `model-slot-material-missing` (for the model and for the
wreck it leaves), with the remedy, and counts them in its coverage (`slotMaterialsMissing`)
([project_checks.py](../../tools/mapmaking/project_checks.py) `check_slot_materials`). The skill's models page and
contracts section 27g say so ([models.md](../../tools/mapmaking/skill/references/models.md),
[editor-contracts.md](../../research/editor-contracts.md)).
[test_missing_assets_check.py](../../tools/mapmaking/tests/test_missing_assets_check.py) checks a project with all
four missing, each a warning, and none once they are in the workspace.

Checked with the editor suite's `-k Missing` and the mapmaking suite's `-k MissingAssets`, `-k skill` and `-k check`.
An agent finds the new finding in `mapmaker check project`'s report, under the models part, as it finds the wreck's.
