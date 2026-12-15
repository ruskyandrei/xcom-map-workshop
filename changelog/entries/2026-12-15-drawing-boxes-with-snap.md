### New building boxes follow the current Snap setting

Removed KB-40 from [Known bugs](../../KNOWN-BUGS.md). The [Buildings view](../../tools/viewer/web/buildings_wiring.js)
uses the same [height and footprint rules](../../tools/viewer/web/floors.js) in maps and prefabs.
Snap off gives continuous corners and bottom. Fine uses 24 units and Tile includes the two end tiles.
Choosing a floor explicitly keeps its height. A click with no drag gives a 24-unit square or one tile.
See the [guide](../../tools/release/guide/guide.html).

Checked [browser drags and undo](../../tools/viewer/tests/browser_controls.py) in all three modes and
[rule tests](../../tools/viewer/tests/map_buildings_test.mjs) for fractional heights, reverse drags,
clicks and bounds. The existing mapmaker patch apply building operation takes exact coordinates.
Checked [fractional boxes](../../tools/mapmaking/tests/test_project_edits.py), the
[building reference](../../tools/mapmaking/skill/references/buildings.md), guide and repo.
No game run or format change.
