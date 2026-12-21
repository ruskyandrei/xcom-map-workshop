### Reimporting a source map clears the prefab warning

The Add panel and Open window used the last All maps scan to decide which source maps were missing.
That scan can lag behind imports and removals. The [prefab list](../../tools/viewer/prefabs.py) now checks
package names against the [sources used for placement](../../tools/viewer/library_donors.py).
The [map menu](../../tools/viewer/web/map_menu.js) refreshes the [shared list](../../tools/viewer/web/prefab_library.js)
after changes, even if a previous request is still in flight. Both views use the same
[warning](../../tools/viewer/web/prefabs.js). Saved prefabs stay untouched.

The [command help](../../tools/mapmaking/page_steps.py) and [prefab reference](../../tools/mapmaking/skill/references/prefabs.md)
describe `missingMaps` in `mapmaker prefab list --json` and
[`mapmaker prefab list --editor --json`](../../tools/mapmaking/editor_reads.py).
[Command](../../tools/mapmaking/tests/test_editor_reads.py), [route](../../tools/viewer/tests/test_map_import.py)
and [page logic](../../tools/viewer/tests/prefab_library_test.mjs) tests cover reimport during a scan, a second
missing source and a late response. A headless browser showed both warnings appear on removal and clear after
moving and reimporting a synthetic package without a reload. This checks package availability only.
[KB-68](../../KNOWN-BUGS.md#kb-68-a-map-imported-while-all-maps-is-reading-the-maps-lends-nothing-until-they-are-read-again)
still applies to the pieces listed in All maps.
