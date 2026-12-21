### Share selected library assets in a single ZIP

In [Open → Assets](../../tools/viewer/web/asset_library.js), **Export pack…** adds temporary ticks to
saved cards. Search and change filters without losing the selection. The [review](../../tools/viewer/web/asset_pack.js)
shows each automatic addition, its owner and the size of the ZIP. [Pack preparation](../../tools/viewer/asset_packs.py)
includes wrecks, model bindings, saved wall looks, retained sources and picture materials once. It refuses
missing or damaged files and checks that a download still matches the review.

Use **Import…** or drop the ZIP. The [import window](../../tools/viewer/web/asset_import.js) puts conflicts first,
defaults to keeping both and shows which assets will be reused. **Imported pack** shows the resolved cards.
[Workshop bundles](../../tools/viewer/asset_bundles.py) stay at version 1 unless they carry multiple looks.
Version 2 needs an updated editor. [Import](../../tools/viewer/asset_exchange.py) remaps incoming references
and stages the look files with the other assets in [one recoverable change](../../tools/viewer/asset_store.py).
Game resources still come from the receiving installation.

The [installed instructions](../../tools/release/INSTALLED-AGENTS.md), [skill](../../tools/mapmaking/skill/references/models.md)
and [command help](../../tools/mapmaking/asset_bundle_commands.py) describe
`mapmaker asset export --select model/crate --select look/brick --preview`. Repeat with the returned
`--stamp` to write the reviewed ZIP. Inspect it with `mapmaker asset import <bundle.zip> --preview`.
These commands work in the workspace. The user controls imports into their editor.

Checked [two workspaces and offline builds](../../tools/mapmaking/tests/test_exchange_two_workspaces.py),
[pack validation](../../tools/viewer/tests/test_asset_packs.py), [HTTP routes](../../tools/viewer/tests/test_asset_exchange_routes.py),
[interrupted multi-look imports](../../tools/viewer/tests/test_look_bundles.py) and
[selection rules](../../tools/viewer/tests/asset_pack_test.mjs). The [asset-packs browser run](../../tools/viewer/tests/browser_assets.py)
checked selection and review at 1280, 1024 and 800 pixels, a fresh second library, cancellation, repeat import,
a material alone, placement and Keep both. Page names, release contents and installed help were checked too.
No in-game run was made.
