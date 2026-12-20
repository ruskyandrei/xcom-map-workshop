### Paint independent textures over the selected ground

The [Piece panel](../../tools/viewer/web/texture_brush.js) accepts a new game or library
picture with each stroke on a patch, block or gentle ramp. Keep the base assignment, switch
brushes and repeat settings, and erase back to the base. The [material reader](../../tools/bake/paint_pictures.py)
resolves colour and available normals. [Preview](../../tools/viewer/baked_preview.py) reuses
unchanged pages. [Build](../../tools/bake/baked_writer.py) streams the large mip levels,
keeps the sides and collision, and uses wider sample spacing beyond 256 pages.

Use `mapmaker looks material --on paint`, `mapmaker looks material --mine` and
`mapmaker api paint`. Supply a stroke source and verify the layer weights with
`mapmaker paint inspect`. The [shipped skill](../../tools/mapmaking/skill/references/ground.md#paint-a-ground-patch)
and [guide](../../tools/release/guide/guide.html#ground-paint) describe the workflow.
[Agent tests](../../tools/mapmaking/tests/test_paint_palettes.py) cover map and prefab edits,
dry runs and readback. [Geometry tests](../../tools/bake/tests/test_texture_ground.py) cover
all catalogued ground looks. [EXP-225](../../research/experiments/EXP-225-texture-brush.md)
records browser undo, redo and reload, compressed borders, three LWR battles and movement.

Initial previews of large surfaces can take several seconds. The independent brush works on
one top at a time and uses opaque pictures. Shader effects such as transparency and animation
are omitted. Original New map planes and breakable floor wear retain their separate tools.
