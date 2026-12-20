### Keep restaurant wood clean and brick stripes aligned on made pieces

Removed KB-107 and KB-108 from [Known bugs](../../KNOWN-BUGS.md). The
[Build](../../tools/bake/frac_walls.py) keeps the clean wood blend on generated slabs whose
secondary texture is charred wood, preserving the damage mask. The [view](../../tools/viewer/web/scene_pieces.js)
uses each generated mesh's own colours even when the original has the same number of vertices.
Original pieces and copies retain their paint.

[Wall measurement](../../tools/bake/wall_measure.py) records the repeat period for each scaled
material in the [catalogue](../../tools/bake/looks/walls.json). [Wall faces](../../tools/bake/wall_profile.py)
carry those periods across material changes. The [generator](../../tools/bake/frac_wall.py) keeps
[texture coordinates](../../tools/bake/free_form.py) close to zero by removing whole repeats of the
material. The [Bar wall](../../tools/bake/wall_looks.json) follows the same rule. Rebuild existing maps.

Agents can find both behaviours in the [building guide](../../tools/mapmaking/skill/references/buildings.md#wall-faces-and-materials)
and through `mapmaker api wall` and `mapmaker api slab` for [maps](../../tools/mapmaking/map_doc.py)
and [prefabs](../../tools/mapmaking/prefab_doc.py). Used those map methods to make three joined walls
and three 8 × 8 slabs in a scratch project. Compared the quick build's compressed package with the
preview meshes. See [F-431 and F-432](../../research/findings-register.md#rendering).
Checked [paint transfer](../../tools/bake/tests/test_frac_walls.py), [scaled textures](../../tools/bake/tests/test_texture_mapping.py),
[wall measurements](../../tools/bake/tests/test_wall_measure.py), [preview paint](../../tools/viewer/tests/made_paint_test.mjs),
[API help](../../tools/mapmaking/tests/test_generator_api.py), targeted compiler, viewer and mapmaking
tests and the repository suite. No battle check.
