### A Blender script exports a model as the editor reads it, and ships with its guide

The asset library's stage L1c, item 8. [export_for_workshop.py](../../tools/blender/export_for_workshop.py), run
inside Blender (its Text editor, or `blender <scene.blend> --background --python ... -- --out <model.glb>`), exports
the selected objects from a temporary copy of their evaluated meshes (modifiers applied, triangulated, a rigged mesh
in its pose or its rest pose), each at its own origin, with their `UCX_`/`UBX_` collision objects (named for their
parts, never drawn, those for no part said), normals, tangents and texture coordinates, optionally a second set laid
out for the lightmap (`--lightmap-uv`, Smart UV Project, so faces stay joined), and their pictures inside one `.glb`.
A material whose surface is fed by anything but pictures is named and the export stops (`--force` writes it without
those inputs), as procedural materials must be baked to images first. The copy is deleted and the scene, its names
and its selection are left as they were.

It imports Blender's `bpy`, so nothing of ours imports it. The release ships it as an extra
([make_release.py](../../tools/release/make_release.py) `EXTRAS`) with its guide page,
[BLENDER-EXPORT.md](../../tools/release/BLENDER-EXPORT.md), staged as `Models from Blender.md` at the release's top
and named in the getting-started page's table of where things are
([GETTING-STARTED.md](../../tools/release/GETTING-STARTED.md)).

**For agents.** The skill's [models page](../../tools/mapmaking/skill/references/models.md) names the script and its
guide, so an agent points a user who works in Blender to them.

**Checked** by [test_blender_export.py](../../tools/bake/tests/test_blender_export.py), which loads the script
without Blender (a stand-in `bpy`, and none): its options, its helpers' names held to the model reader's own rule, its
reading of a material's inputs, the exporter's settings, its words outside Blender, and that nothing of ours imports it
and the release ships it with its guide. Run once in Blender 5.2 on a scratch scene (a bevelled cube with a picture
material and its `UBX_` box, a sphere with a noise material): it stopped naming the noise material; with `--force
--lightmap-uv` it wrote a `.glb` that the model reader read with both parts, the box helper matched, tangents and a
second texture set (12 light charts by the second set, 3,012 corners joined to 2,108 vertices), and the scene kept its
three objects and no temporary collection.

**Gaps.** The plan's optional bridge (the editor running Blender itself, D12) is a later step; the script is not run by
any test, which would need Blender.
