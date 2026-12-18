### A model's slots keep their glow's hue, take their vertex colours and say what they are drawn without

The asset library's stage L1c, item 2: what a model's material slot becomes in the game
([model_slots.py](../../tools/bake/model_slots.py), written by [material_make.py](../../tools/bake/material_make.py),
`WRITER_VERSION` 2).

- **The glow keeps its hue** (F-483, F-531): the game's glow is the colour texture times the glow mask, so where the
  emission (its picture times its factor and strength) is lit the colour texture now carries the emission's hue at
  full value, blended with the base colour where the glow is faint, and the glow comes out as the file's emission. A
  slot's `glow` in `asset.json` sets its glow strength (the game's `EmsValue`, 0 to 16, 1 left out).
- **Vertex colours** (`COLOR_0`, now read by [model_file.py](../../tools/bake/model_file.py) with the second texture
  coordinates and the tangents, for the later items) are multiplied into the base colour once in linear light: one
  colour into the factor, varying ones painted into the colour texture through the texture coordinates, averaged
  where faces share texels (and said).
- **Shine** from roughness and metal as before, with the approximation for metals said.
- **Slot bindings**: a slot may name a `material` instead of the file's own, `{asset, revision}` of the store (refused
  when the store lacks it, 422 `slot-material`) or `{game}`; the Build still draws the file's own and says so
  (binding comes with the material store's builder). `asset_store.reset_slot` gives the file's own binding back
  ([asset_store.py](../../tools/viewer/asset_store.py)). Records written before read as they were.
- **Never silently**: the import (`facts.slots`), the asset's cached geometry (`materials`,
  [asset_model.py](../../tools/bake/asset_model.py), `ASSET_MODEL_VERSION` 3), `mapmaker asset show` and the compile
  report (once an asset, [model_edits.py](../../tools/editor/model_edits.py)) say what each slot's conversion changes or
  leaves out: its glow's colour change, its occlusion left out, a cut-out or glass slot drawn opaque, a double-sided
  one drawn from its front, its vertex colours, a library material not bound yet. Contracts sections 24 and 26.4
  ([editor-contracts.md](../../research/editor-contracts.md)).

**For agents.** `mapmaker asset import` and `mapmaker asset show <id>` give each slot's row in `data.materials` (its
binding, glow strength, alpha mode, sides and notes) and its notes as findings (`slot-...`); the skill's
[models page](../../tools/mapmaking/skill/references/models.md) says what each means.

**Checked** by [test_model_slots.py](../../tools/bake/tests/test_model_slots.py) (the hue at full mask and the blend
below it, the emissive factor and a strength past one, one and varying vertex colours, stacked faces averaged and
said, a tiled texture, the painting's bound, shine and metal, occlusion, a cut-out, glass and two sides, a library
material, the instance's glow strength), [test_asset_store.py](../../tools/viewer/tests/test_asset_store.py) (a slot's
glow and material kept, each refusal, Reset back to the import's digest),
[test_compiler_model.py](../../tools/editor/tests/test_compiler_model.py) and
[test_asset_commands.py](../../tools/mapmaking/tests/test_asset_commands.py), with fixtures made in code
([shared_fixtures.py](../../tools/tests/shared_fixtures.py) `Glb.material` and `Glb.mesh` take more fields), and on a
real model offline (F-531).

**Gaps.** Not played. A slot's library material is recorded and checked but not drawn; the highlight's colour and
power stay the control's for every slot (a written recipe is a later stage); cut-outs, glass and double-sided faces
are a later stage. No command sets a slot's glow yet: this stage's map maker item adds it.
