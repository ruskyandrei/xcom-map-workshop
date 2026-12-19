### Tree crowns and scorched ground in both editor looks

[Export 65](../../tools/viewer/export.py) and [library piece 16](../../tools/viewer/library_assets.py)
include the [game's complete tree mesh](../../tools/viewer/mesh.py) for pines, gnarly trees, cherry trees,
snowy pines and two burning pine variants. The [view](../../tools/viewer/web/scene_pieces.js) keeps the
crown at every zoom. The game can hide it up close. Both the [map](../../tools/viewer/baked_light.py) and
the [last baked Build](../../tools/viewer/build_light.py) use the full tree's lightmap and shadow.
Picking, [Drop to surface](../../tools/viewer/web/drop_mesh.js), floor listings and
[Keep outside](../../tools/viewer/web/clear_map.js) still use the trunk. Saved projects and game files are unchanged.

The [shader reader](../../tools/viewer/shader_slice.py) now follows texture coordinates multiplied by
absolute constants ([F-221](../../research/findings-register.md#f-221-the-local-factorys-see-through-base-pass-reads-its-uvs-through-abs-of-a-literal)).
Charring planes use the game's colour and opacity mask. Separate projected decal actors remain outside the preview.

Checked the [two meshes and their lighting](../../tools/viewer/tests/test_tree_mesh.py),
[placement and damage](../../tools/viewer/tests/tree_preview_test.mjs) and
[scorch opacity](../../tools/viewer/tests/test_shader_slice.py). In a scratch copy of a farm project,
15 intact trees had crowns and 13 scorch planes had mottled edges in Game and Neutral. Compared with a
previous in-game capture of the crash site. No new battle run. The browser checks for Clear map, Drop to
surface, the Add panel and API names passed.

Agents can use the existing [picture commands](../../tools/mapmaking/skill/references/pieces.md).
Checked in a fresh workspace with `mapmaker shots map LAbductor_FarmOutskirts --at 95,4,7 --distance 3200 --look game`
and `mapmaker shots map CSmallScout_Farm --at 34,20,0 41,26,0 --distance 1290 --look game`.
