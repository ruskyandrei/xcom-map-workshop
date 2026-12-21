### Remove unused asset page exports

Reference checks found no users for the material file-list wrapper, the wreck tile menu
constant or the two old [bake labels](../../tools/viewer/web/asset_bake_rules.js).
Removed those bindings and the private capitalisation helper. Kept the server route.
[Model wiring](../../tools/viewer/web/model_wiring.js) now uses the existing
[asset API](../../tools/viewer/web/asset_api.js) for individual models with the same
request options as before.

Checked one encoded request for simultaneous readers in the
[request tests](../../tools/viewer/tests/asset_requests_test.mjs), the asset rules and
the page name check. These internal bindings have no effect on command discovery.
Agents still inspect the same model records with `mapmaker asset show`.
