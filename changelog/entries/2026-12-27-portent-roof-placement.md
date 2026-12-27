### Restore Portent's missing roof surfaces for viewing and placement

The [mesh reader](../../tools/viewer/mesh.py) now ignores painted holes on
components the game keeps whole. The [map exporter](../../tools/viewer/export.py),
[piece library](../../tools/viewer/library_assets.py) and
[shape checks](../../tools/shapes/geometry.py) agree on which triangles remain.
Map export 67 and library piece version 19 refresh older data on demand.
[Break](../../tools/bake/native_copy.py) and [custom health](../../tools/bake/native_durability.py)
start from the visible roof, preserving deliberate damage.

On [original Portent](../../research/experiments/EXP-250-portent-roofs.md) all
318 saved roof positions now meet their surfaces, including 59 previously missed.
An independent review compared both roofs before and after, selected them and
pasted an air conditioner at each height. Break, Repair, undo and redo worked
on the shop roof and its library copy in a prefab. Drop to Surface caught the
unit there. The damaged walls and skylight openings stayed open.

See [mapmaker drop --help](../../tools/mapmaking/surface_drop.py) and the
[placement guide](../../tools/mapmaking/skill/references/placement.md).
The [workspace regression](../../tools/mapmaking/tests/test_page_steps.py)
prepares Portent and checks a dry run over the former gap without saving.
Targeted viewer, shape, mapmaker and build tests passed, including
[readback of a cut roof and two copies](../../tools/bake/tests/test_native_durability.py).
The LWR 3 battle confirmed both original roof heights. The beam undersides were
obscured, and the edited builds were checked offline.
