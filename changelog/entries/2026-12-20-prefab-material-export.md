### Offer a prefab bundle for picture materials even without models

[Open → Prefabs → Export](../../tools/viewer/web/prefab_browser.js) now offers **Include assets** when a
made surface uses a picture material and the prefab has no models. It reports unavailable assets before
download. A failed dependency check now shows the error. A prefab with no dependencies still downloads as JSON.
The [builder's JSON command](../../tools/viewer/web/map_menu.js) points to the bundle choice.

Use `mapmaker prefab export <prefab> --with-assets` to include materials, models and wrecks. Without the
flag, [mapmaker](../../tools/mapmaking/asset_bundle_commands.py) names the references and offers the same
command for a prefab with materials alone. See [prefabs](../../tools/mapmaking/skill/references/prefabs.md)
and [models](../../tools/mapmaking/skill/references/models.md).

A [workspace test](../../tools/mapmaking/tests/test_asset_bundles.py) exported a step with one material
and imported the bundle in a fresh workspace. It keeps the same [fixture](../../tools/tests/shared_fixtures.py)
as the [exchange tests](../../tools/viewer/tests/test_asset_exchange.py).
The [choice text](../../tools/viewer/web/asset_exchange_words.js) has
[Node checks](../../tools/viewer/tests/asset_exchange_words_test.mjs) for references, mixed assets and
missing materials. The [browser check](../../tools/viewer/tests/browser_assets.py) toggles the checkbox
and reads the downloaded manifest.
