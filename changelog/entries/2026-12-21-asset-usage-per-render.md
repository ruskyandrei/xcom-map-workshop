### Count assets in the open document once per redraw

The [Assets window](../../tools/viewer/web/asset_library.js) shares [one set of rows and
counts](../../tools/viewer/web/asset_words.js) across chips, search and cards. Each redraw
reads the current roots. A material on two faces and in paint on the same piece counts
once. [Replace](../../tools/viewer/web/material_cards.js) still includes affected model
and wreck slots. The [saved-look query](../../tools/viewer/web/saved_look_wiring.js)
uses the shared rule for a single look. The [page](../../tools/viewer/web/app.js) and
[Open menu](../../tools/viewer/web/map_menu.js) no longer ask it for each card.

The [render test](../../tools/viewer/tests/asset_requests_test.mjs) first failed at
200,000 root visits for 100 model cards and 1,000 placements. All and In this map now
both take 1,000 visits, down from 200,000 and 300,000, with one card-list replacement
each. Medians of five warm draws in Node with synthetic placements and a stand-in
document gave these times for In this map.

| Fixture | Redraw, before and after | Search input, before and after |
| --- | --- | --- |
| Map, 150 cards and 5,000 placements | 48.25 to 2.34 ms | 28.38 to 1.21 ms |
| Prefab, 100 cards and 1,000 placements | 7.01 to 1.00 ms | 2.50 to 0.17 ms |

These timings exclude real browser layout and drawing. The [mixed asset](../../tools/viewer/tests/asset_words_test.mjs)
and [replacement](../../tools/viewer/tests/model_wiring_test.mjs) cases cover matching
walls, deleted roots, repeated materials and wrecks. The counts stay in the page.
Agent commands, saved documents and server responses are unchanged.
