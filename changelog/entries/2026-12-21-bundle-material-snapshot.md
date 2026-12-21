### Use one material snapshot for a bundle review

[Import planning](../../tools/viewer/asset_exchange.py) shares the checked
[store records](../../tools/viewer/asset_store.py) across models, materials and saved looks.
The asset kinds retain their own identity and risk rules, with shared choices and ID reservation.
The final review holds the asset lock through the write. Where the bundle relies on local
dependencies, the [Import window](../../tools/viewer/web/asset_exchange_words.js) sends
their [review digest](../../research/editor-contracts.md) too. The change removes 25 net
lines from shipped Python and JavaScript without adding a module.

[Regression tests](../../tools/viewer/tests/test_bundle_missing_materials.py) counted five
material loads for five records and checked a concurrent writer and a same-revision replacement.
Checked conflicts, reuse, rollback, the page's review payload and the
[workspace commands](../../tools/mapmaking/tests/test_asset_bundles.py) offline.
Agents can use `mapmaker asset import <bundle.zip> --preview` as described in the
[help](../../tools/mapmaking/asset_commands.py) and [skill](../../tools/mapmaking/skill/references/models.md).
