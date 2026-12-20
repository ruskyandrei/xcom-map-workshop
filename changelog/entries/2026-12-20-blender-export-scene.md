### Preserve object names and selection when exporting models from Blender

The [Blender exporter](../../tools/blender/export_for_workshop.py) now removes its temporary
objects before restoring the originals' names. Blender used to add a numeric suffix to each
source name and the script lost the selection. It also clears partially made copies, restores
the active object and armature pose, and reports a cancelled export. Lightmap UV generation
edits only the copy and uses the new layer even if the first is already named Lightmap.

In Object Mode, place the model's intended pivot at the world origin. The installed
[Models from Blender guide](../../tools/release/BLENDER-EXPORT.md) and the
[map-making skill](../../tools/mapmaking/skill/references/models.md) explain the shared pivot.
Agents can use the existing `mapmaker asset import <model.glb>` and `mapmaker asset show <id>`.

All ten [exporter tests](../../tools/bake/tests/test_blender_export.py) passed. The name and
partial-copy cases failed before the fix. In headless Blender 5.2, repeated exports and forced
errors during copying, UV unwrapping and export setup left the scratch scene intact. A temporary
workspace imported and inspected the GLB. The reader preserved the offsets of the model and its
box helper and moved them together with a changed pivot. Other Blender versions were not checked.
