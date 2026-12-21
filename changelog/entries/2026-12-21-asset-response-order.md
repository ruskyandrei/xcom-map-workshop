### Keep the latest asset records and weight estimates

The [model reader](../../tools/viewer/web/model_wiring.js) now shares the current request
per asset and ignores superseded responses and mesh redraws. A failed connection can be
retried. The [Assets window](../../tools/viewer/web/asset_library.js) and
[saved looks](../../tools/viewer/web/saved_look_wiring.js) discard obsolete listings.
The [page](../../tools/viewer/web/app.js) also refreshes pending model reads after an
import or deletion and updates visible weight estimates when the project's Build changes.
This resolves KB-217.

[Controlled responses](../../tools/viewer/tests/asset_requests_test.mjs) reproduced a
revision rollback, a shrinking list, stale light estimates and obsolete mesh replacement.
All twelve cases passed after the fix, together with seven related Node test files and
the page name check. These tests simulate request ordering. They do not measure network
latency. Only browser caches and redraws changed. Agents still use
[`mapmaker asset list --editor` and `mapmaker asset fetch <id> --editor`](../../tools/mapmaking/skill/references/models.md)
to read the editor's library and `mapmaker asset show <id>` to inspect a local asset.
