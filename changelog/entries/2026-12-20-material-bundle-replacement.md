### Show which pieces a material replacement will change

The Import window now lists affected pieces when a material conflict is set to **Replace yours**. This removes
KB-207 from [Known bugs](../../KNOWN-BUGS.md). [The bundle check](../../tools/viewer/asset_exchange.py) supplies
the IDs of models that use the material directly or through a wreck. [The page](../../tools/viewer/web/material_cards.js)
counts their open placements and pieces naming the material in a zone, once per piece. This works before the page
has drawn a wreck. [The warning](../../tools/viewer/web/asset_exchange_words.js) appears beside
[the choice](../../tools/viewer/web/asset_import.js) together with the saved projects and prefabs.

[Import completion](../../tools/viewer/web/map_menu.js) now uses [the existing refresh path](../../tools/viewer/web/app.js)
for changed models and materials. [A wreck](../../tools/viewer/web/model_wreck.js) that is on show or placed
already destroyed takes the new mesh and materials when its record is read again.

Agents can check `mapmaker asset import <bundle.zip> --preview` before replacing anything. A conflict's
`uses.projects` now includes [workspace projects](../../tools/mapmaking/asset_bundle_commands.py) alongside
`uses.prefabs`. A material's `uses.models` includes indirect users. See
[the import help](../../tools/mapmaking/asset_commands.py) and [the shipped reference](../../tools/mapmaking/skill/references/models.md).

Checked [the server's counts](../../tools/viewer/tests/test_bundle_replace_uses.py),
[the command](../../tools/mapmaking/tests/test_asset_bundles.py), the shipped skill texts, bundle routes,
[the wording](../../tools/viewer/tests/asset_exchange_words_test.mjs) and
[the page's counts](../../tools/viewer/tests/model_wiring_test.mjs). [The browser check](../../tools/viewer/tests/browser_assets.py)
ran on a scratch prefab and the Bar. Replace counted one unsaved wagon through its wreck, then two pieces with
the wreck itself placed too. Keep both cleared the warning. Replacing changed the material on both the placed mesh
and the displayed wreck. A separate prefab check also verified a wagon set to start destroyed. No game run.
