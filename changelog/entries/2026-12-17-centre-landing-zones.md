### Tile snap centres new and pasted landing zones on game tiles

Removed KB-103 and KB-104 from [Known bugs](../../KNOWN-BUGS.md).
[Add and Paste](../../tools/viewer/web/zones_wiring.js) use the
[game tile centre](../../tools/viewer/web/spawns.js) and suspend the selected zone's handles
until placement or Escape. A mission without a landing to use follows Snap when making one
at the grid midpoint. Existing zones keep their positions. The [Kind tooltip](../../tools/viewer/web/index.html)
and [guide](../../tools/release/guide/guide.html#landingzones) explain the soldier dots, the
evacuation rectangle and why the front soldier can start outside.

Use [mapmaker api landing_location](../../tools/mapmaking/map_doc.py) to get the same coordinates.
The [change list help](../../tools/mapmaking/change_lists.py) and
[skill](../../tools/mapmaking/skill/references/missions.md#landing-zones) explain exact placement
and checking the result with `mapmaker features <key> --json`.
[API tests](../../tools/mapmaking/tests/test_map_doc.py) and the
[page tests](../../tools/viewer/tests/clear_map_test.mjs) share [tile cases](../../tools/viewer/tests/zone_cases.json).
The [browser check](../../tools/viewer/tests/browser_clear.py) reproduced the offset on URB_Bar
and checked the six dots, Paste, Escape, undo and Ctrl+D. Also checked all three Snap settings
for a mission with no landing, agent help, skill texts, guide, page names and repo.
No new battle was run. See [F-421](../../research/findings-register.md#tiles-cover-and-placement).
