### Keep foliage cutouts when previewing imported pieces

A masked game material can have a zero clip setting and still cut leaves and flowers with a signed mask in its
shader. The [3D view](../../tools/viewer/web/scene_pieces.js) now applies that mask after the shader and all its
textures load. The depth pass keeps its texture. Imported [library pieces](../../tools/viewer/library_assets.py)
use the install's shader cache when they have none beside them, just as a complete map export does. Piece cache
version 18 refreshes old templates on demand. The seven [installed piece fingerprints](../../tools/viewer/tests/piece_fingerprints.json)
are unchanged.

[Regression tests](../../tools/viewer/tests/test_material_programs.py) reproduced both failures before the fixes.
The viewer tests checked WebGL pixels either side of the mask threshold, opaque materials and missing shaders,
shader lookup order, cached templates, prefetch and library exports. An independent review found the missing
shader on imported copies after the first change. After the cache fix the reviewer tried selection, orbit,
deselection and both looks on a source map and a new map with copied trees, plus the prefab builder in Neutral.
The foliage and bark looked correct and the views stayed editable. Agents see the same fix via the existing
`mapmaker shots` commands. Comparison views used the same capture path, with no new controls, permissions
or project fields. The offline lighting bake still uses solid triangles for foliage shadows.
