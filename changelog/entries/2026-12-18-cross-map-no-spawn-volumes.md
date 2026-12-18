### Copy no-spawn volumes between maps

Ctrl+C or Ctrl+X in the Spawns view now brings no-spawn volumes to the next map opened in the same tab.
Ctrl+V and a click place them together. The [clipboard](../../tools/viewer/web/clipboard.js) used to drop
all spawn markers on a map change. It now [carries the boxes and both exclusion switches](../../tools/viewer/web/carried_clip.js)
and uses the destination map's own template, including the new-volume fallback. Other spawn points stay on their map.
[Placing copied volumes](../../tools/viewer/web/spawns_wiring.js) follows [Snap](../../tools/viewer/web/spawns_view.js)
without resizing the boxes or changing their spacing. One undo removes the paste.

The [carried-copy browser check](../../tools/viewer/tests/browser_controls.py) reproduced the empty clipboard
before the fix. It now places a resized volume from Bar on Police Station and a pair back on Bar, checks both
switches and offsets and undoes the pair. Two saved Police Station projects compiled without warnings or errors,
including one where a Meld point selected with the volume stayed on Bar.
The [clipboard](../../tools/viewer/tests/carried_clip_test.mjs)
and [placement](../../tools/viewer/tests/spawns_view_test.mjs) tests cover mixed selections, a destination
without a template, malformed data and all three Snap settings.

Agents can find the existing `volume` operation in [mapmaker patch apply --help](../../tools/mapmaking/change_lists.py)
and the [installed skill](../../tools/mapmaking/skill/references/editing-a-project.md).
The [command test](../../tools/mapmaking/tests/test_project_edit_missions.py) checks two boxes with opposite
switches and no source actor. Targeted compiler and skill checks passed. No in-game check.
