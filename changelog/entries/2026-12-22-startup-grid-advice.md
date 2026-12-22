### Warn about wide grids before mission startup

[Map compilation](../../tools/editor/mission_edits.py) and [New map](../../tools/viewer/new_map.py)
now give one warning from 21 levels or 144,480 cells. The check uses the grid a build will keep,
including inherited height, an unchanged map, a rejected resize or a prefab stage.
[Map grid and Clear](../../tools/viewer/web/clear_map.js) use the
[same rule](../../tools/viewer/web/project.js). Pod distance remains a separate check.
The editor preserves the requested size on a valid edit. The engine's memory limit is still
unknown, so the startup risk in KB-76 remains.

The [guide](../../tools/release/guide/guide.html#mapgrid), [blank help](../../tools/mapmaking/blank_maps.py)
and [base map reference](../../tools/mapmaking/skill/references/base-map.md) explain the advice.
In a disposable workspace with real LWR inputs, `mapmaker blank Trial --size 128 128 9 --preview --json`
and creation each returned one `blank-grid` warning. Reopening the saved starter for
`mapmaker compile trial --json` returned one `stage-grid-volume` warning at the original size.
Tall grids keep `stage-levels-tall`.

The [shared cases](../../tools/viewer/tests/startup_grid_cases.json), New map, compiler stage,
prefab stage, blank command, compile, skill text and Node checks passed. Independent browser review
covered New map, grid restore and undo, Clear and the prefab warning list, with pointer and keyboard
at 1280, 1024 and 800 pixels and a short window. The prefab dialog used real stage preparation and
simulated completion. No battle ran.
