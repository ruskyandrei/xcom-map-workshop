### Paint a path over a block and up a slope

The [brush](../../tools/viewer/web/ground_paint_wiring.js) adds elliptical and rectangular
footprints, angle, variation, seeded scatter, leaves and smoothing. The two Ground Forest Dirt
[looks](../../tools/viewer/web/looks.js) now both carry Paint where the verified texture inputs
match. [Joined tops](../../tools/editor/paint_join.py) share strokes on compatible full edges.
The same checks serve the [viewer](../../tools/viewer/paint_selection.py) and
[mapmaker](../../tools/mapmaking/skill/references/ground.md). Use `mapmaker api paint` for
multi-target authoring and `mapmaker paint inspect` to check samples. The
[guide](../../tools/release/guide/guide.html#ground-paint) describes brush settings.

Verified brush and mesh tests, [selection tests](../../tools/viewer/tests/test_paint_selection.py),
agent commands, the [native edit lane](../../tools/bake/tests/test_native_copy.py), and a browser
stroke across an eight-tile block and ramp with one undo and redo. Both Quick and baked builds
completed. A separate browser check saved a 17.5° rectangle with scatter followed by Smooth.
Joins require continuous UVs and colours. Smooth is limited to one logical surface.
