### A placed model is made as one mesh where the real limits allow, and its own light is weighed

A private trial on a real model (21,020 triangles, one material, four pictures) built quick and baked into a scratch
URB_Bar found three faults, fixed here.

- **A needless cut.** The model at its own size was made as two meshes although its 62,966 corners fit one: the
  lightmap packer took the smallest rectangle by area, a long thin one past 1,022 texels a side, where a squarer one
  fitted. [made_mesh.pack_rect](../../tools/bake/made_mesh.py) takes a `limit`: the smallest rectangle within it where
  there is one; a placed model's charts are packed with it ([made_model.py](../../tools/bake/made_model.py)), every
  older kind as before. A model's corners are counted three a triangle, as the writer writes them (F-480).
- **The Build's request lacked the model's box**, which the copy tool seeds its tiles over: the compiler's `build` now
  carries it ([model_edits.py](../../tools/editor/model_edits.py)), and the compiler's test holds its request to the
  Build's own check.
- **A placement's own light** is weighed: its component's lightmap textures as the relight left them
  ([model_weight.py](../../tools/bake/model_weight.py) `own_light`).

Checked: `run_tests.py bake -k test_model_build -k test_made_model -k Cuts -k test_made_shell`, `editor -k
test_compiler_model`; the trial's quick and baked builds (numbers in the findings register, F-480).

Known gaps: a placement's shadow maps are not yet found from its component, so the weight's light counts its
lightmaps alone.

Agent use: none changes.
