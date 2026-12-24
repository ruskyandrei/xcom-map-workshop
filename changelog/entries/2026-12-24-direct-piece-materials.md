### Apply a material directly to a plain wall, floor, roof or ground shape

The [piece panel](../../tools/viewer/web/made_panel.js) offers Material and Look together in maps and prefabs.
The [material picker](../../tools/viewer/web/material_preview.js) previews a choice on the affected pieces,
shows their count and lets a wall take one face or both. Rooms can use inside and outside separately.
Apply makes one undoable edit. The name and swatch stay visible above the detailed controls. An empty
[Mine list of wall looks](../../tools/viewer/web/look_picker.js) links to custom materials with the same search.

The [zone rules](../../tools/viewer/web/zone_rows.js) keep the piece's dimensions and use its default look
for the other parts. The [shipped skill](../../tools/mapmaking/skill/references/materials-from-pictures.md),
`mapmaker patch apply --help` and `mapmaker paint apply --help` describe the material operation.
Use `both` for both wall faces and `top` for floors, roofs and ground. Preview with `--dry-run`, then
verify with `mapmaker inspect` or `mapmaker paint inspect <name> --prefab --json`.
[Map](../../tools/mapmaking/tests/test_project_edits.py) and [prefab](../../tools/mapmaking/tests/test_paint_commands.py)
tests cover the saved records and dry runs.

Checked the [browser workflow](../../tools/viewer/tests/browser_material_pick.py), face details, trims,
reset, undo, ramp slopes and rock handles. Independent pointer and keyboard review covered the map and
prefab panels, rooms, filters, errors and long names at 1280, 1024 and 800 pixels and a short window.
Rechecked fixes for late look thumbnails interrupting the preview, framing on resize, clipped status text,
identifying the far face, slope readouts and missing rock corners. Reopened a scratch project and read its
Quick Build back. The custom material was present on all seven pieces, with the wall trim and slab undersides
preserved. No battle check. The change uses existing game material and geometry formats.
