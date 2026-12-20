### Paint a dirt track on a flat ground patch

Choose the Ground Forest Dirt card marked Paint in the look picker. The [Paint fold](../../tools/viewer/web/ground_paint_wiring.js)
below Texture mapping offers Dirt, Grass, Erase, Fill and Reset paint in both editors. Size the
brush in the view or panel under Snap. Each stroke is one undo step. The [illustrated guide](../../tools/release/guide/guide.html#ground-paint)
shows the controls.

[Project 25 and prefab 13](../../research/editor-contracts.md#25b-ground-paint) preserve local
strokes, including through recovery, copy, mirror, pivot and prefab placement. The
[shared evaluator](../../tools/bake/surface_paint.py) and [indexed mesh generator](../../tools/bake/paint_mesh.py)
supply preview and Build. The [compiler](../../tools/editor/made_edits.py) checks output limits and
[Build](../../tools/bake/frac_walls.py) verifies the actual shader and bindings.

Start at [the installed ground instructions](../../tools/mapmaking/skill/references/ground.md),
`mapmaker api paint` or [`mapmaker paint --help`](../../tools/mapmaking/paint_commands.py).
Use `Doc.paint`, `Prefab.paint`, a project patch or a conditioned prefab edit. Inspect the target
with `mapmaker paint inspect`, compare the forecast with the mesh and read back the saved strokes.
[Command tests](../../tools/mapmaking/tests/test_paint_commands.py) cover dry runs, conflict
handling, retries and inspection.

[EXP-221](../../research/experiments/EXP-221-editable-ground-paint.md) records browser painting,
paired Quick and baked readback, prefab staging and an LWR battle. Also checked the
[brush](../../tools/viewer/tests/ground_brush_test.mjs), [storage](../../tools/viewer/tests/test_surface_paint_store.py),
[compiler](../../tools/editor/tests/test_compiler_paint.py), [mesh parity](../../tools/viewer/tests/test_painted_ground.py),
guide, release contents and repository rules. This first version paints one selected patch with
the original two-layer controls. The temporary drag shows an approximate footprint. Starter
planes, other shapes, breakable floors, custom layers and plain EW verification remain open.
