### A model made in Blender built into a map: a proof of concept

A made shape can hold a part of a new kind, `mesh`: a model read from a `.glb` file (glTF 2.0, as Blender exports
it), drawn as it is. Its skin can ask for a material of the model's own (`custom`): the Build then writes the
model's pictures into the map as textures and a copy of the skin's game material that draws with them. This is a
proof on its branch, not a feature: the editor has no way to bring a model in, and its page still draws such a skin
in the game material's own textures.

- [model_file.py](../../tools/bake/model_file.py) reads the file: triangles with their nodes' transforms, normals,
  texture coordinates, materials and pictures, the change to the game's frame, and the islands of the unwrap.
- `made_shell_mesh.py` (removed in stage L1b; a placed model is [made_model.py](../../tools/bake/made_model.py)) is the part: the model's triangles with a lightmap chart
  for each island, a cut every 2,500 triangles for a model too large for one mesh, and a convex hull round each of
  the model's parts as its collision. The models' folder is the environment's `XCOM_MODELS`
  ([run_tests.py](../../tools/run_tests.py) lists it).
- [material_make.py](../../tools/bake/material_make.py) makes the three textures (colour, normal, a packed shine and
  glow mask; DXT1, every mip in the map) and the material instance.
- [made_shell.py](../../tools/bake/made_shell.py) takes the part and the skin's `custom`;
  [frac_walls.py](../../tools/bake/frac_walls.py) makes each custom material once and binds it in place of the
  look's; [made_store.py](../../tools/bake/made_store.py) counts the new files among those that decide a shape.

Checked by tests (`test_model_import.py`, moved in stage L1b to [test_made_model.py](../../tools/bake/tests/test_made_model.py) and [test_model_build.py](../../tools/bake/tests/test_model_build.py)) on a model the test writes (reading, the frame, the
winding after the mirror, the part's check, collision and limits, the pictures, the mips and a texture's data read
back), the made-shape tests and the repo suite, and in the game:
[EXP-146](../../research/experiments/EXP-146-a-blender-model-in-the-game.md) (finding F-387).

Known gaps: vertices are not joined between triangles; the collision is one hull a part; the glow's strength was
tried only at the base material's; saving and loading, see-through parts and several materials were not tried.

Agent use: none at the time: the proof had no command and no API, and its generator was not shipped. A model is
brought in now with `mapmaker asset import <file.glb>` and placed as an asset (the asset library plan).
