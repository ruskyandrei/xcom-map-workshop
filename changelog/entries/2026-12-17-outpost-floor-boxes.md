### Edit the Research Outpost roof boxes

Both Research Outpost maps end the main building with a third floor containing a single null volume.
[Export 62](../../tools/viewer/export.py) [leaves unused slots off the end](../../tools/viewer/scene_metadata.py)
of an editable building so Buildings can move and size all ten boxes. Gaps, cutdown targets, unlisted
references and floors with other saved fields still count. A building with a missing box on such a floor
stays read only. The donor library keeps its original records.

Agents can find each volume with [`mapmaker scene buildings <map> --boxes`](../../tools/mapmaking/game_scene.py)
and read or change it with [`mapmaker api base_floor_box`](../../tools/mapmaking/map_doc.py).
The [building guide](../../tools/mapmaking/skill/references/buildings.md) shows how to raise a roof box.
The generator and [compiler](../../tools/editor/building_edits.py) share the rule for fixed buildings.

Checked both installed packages and the [export boundary cases](../../tools/viewer/tests/test_materials_and_floors.py).
The [browser check](../../tools/viewer/tests/browser_buildings.py) stretched, copied, deleted and restored
boxes on the original map. The [native readback](../../tools/bake/tests/test_building_edits.py) raised
`XComFloorVolume_32` by 24.5 units and retained the volume names and both floors' piece lists.
The [command](../../tools/mapmaking/tests/test_game_scene.py) and [generator](../../tools/mapmaking/tests/test_map_doc.py)
tests checked discovery, editing, reopening, compilation and refusals. Targeted viewer, editor, bake,
mapmaking and repo checks passed. These checks cover the editor and package data. A custom roof still
needs its own cutaway check in the game.
