### A node drawn in several materials is one part with one hull

Fixes KB-169. The model reader ([model_file.py](../../tools/bake/model_file.py) `read`) began a part at each primitive
of a mesh, and glTF (Blender's export) draws each material of a mesh as a primitive of its own, so a node of six
materials was six parts of one name. With collision mode Hulls a cube drawn in a material a face had six flat parts
and no solid at all. Now a part is an instance, as the reader's notes say: one for each node that draws a mesh, every
primitive's triangles in it. A cube in six materials has one hull, the same as the cube drawn in one.

The cause reached further than the hulls (F-930 in the [findings register](../../research/findings-register.md)): a
part is also what the light charts are made within, what a detail level counts and what a slot's backs are kept in.
A node in several materials now has its light charts joined across its materials where an edge is shared in place and
in texture coordinates (a box of two materials unwrapped as one strip lights as one island where it was two), so its
lightmap is laid out anew at its next build. A model whose nodes draw in one material each reads the same parts and
builds the same bytes. No version is raised: every cache of a model's geometry, page mesh, light layout and weight is
named by the reader's code and makes its entry again.

Checked by tests that failed before: [test_model_review_cases.py](../../tools/bake/tests/test_model_review_cases.py)
`PartsByNode` (one part and one hull of eight corners for a node in six materials, the same hull as one material's; two
instances of that mesh two parts; nodes of one material each read as before),
[test_asset_review_cases.py](../../tools/mapmaking/tests/test_asset_review_cases.py) (`mapmaker asset set --collision
hulls` then `asset show`: one piece, no `collision-part-flat`, one part) and
[test_asset_review_routes.py](../../tools/viewer/tests/test_asset_review_routes.py) (the Collision route in mode hulls:
one solid, no flat-part note). The targeted bake, viewer, editor and mapmaking selections of models and assets pass.

**Agent use.** `mapmaker asset show <id>` gives the collision (`data.collision.pieces`) and the parts
(`data.facts.parts`) as the asset view does; the skill's [models reference](../../tools/mapmaking/skill/references/models.md)
now says a part is a node of the file, whatever materials it is drawn in.
