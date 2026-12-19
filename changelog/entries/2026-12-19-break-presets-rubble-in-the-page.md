### The asset view's Breaking section shows dust as Rubble

Stage B2's Breaking section, merged here, lists the presets `break_presets.offered` gives through its preset rows
([asset_break_page.py](../../tools/viewer/asset_break_page.py), `/assets/presets.json` and
`/assets/models/<id>/breaks.json`). Each row's `label` is now `break_presets.label`: the dust preset, offered since
EXP-198, is shown as Rubble (the name the record keeps stays `dust`); the others keep their name with a capital. The
row's shape is unchanged.

Checked with the viewer suite's `test_asset_break_page` (the offered effects dust as Rubble, metal and fire, the car
and large blasts, the dust row's words those of `break_presets.words`), its shared `break_cases.json` and
`asset_breaks_rules_test.mjs`. Agent use: `mapmaker asset show <id>` gives the same labels (`data.breakPresets`).
