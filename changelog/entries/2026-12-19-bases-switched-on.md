### The bases EXP-196 passed are switched on: cut-outs, the glowing base, recipes and backs

A model's file slot is now built as its file asks wherever the game run EXP-196 passed the base (asset library stage
L4a, item 0).

- [`material_bases.py`](../../tools/bake/material_bases.py) `OFFERED` and the
  [support table](../../research/evidence/asset-library-support.md) change together: the recipe on `PROP_Objects`,
  cut-outs on `PROP_Objects` and `PROP_DifOpc_Nrm`, `PROP_DifEms_Nrm` and backs are `played`. Glass stays `built`
  (unclear from its shaded side, F-742), and so does `BLDG_Enterable`, which no Build path reaches yet.
- **What a slot gets by default**, written into
  [research/editor-contracts.md section 26.8](../../research/editor-contracts.md) and the skill's
  [models page](../../tools/mapmaking/skill/references/models.md):
  - an opaque slot keeps the `PROP_Objects` copy;
  - a cut-out is cut on `PROP_DifOpc_Nrm`, by its colour picture's alpha at the colour's own size, where `PROP_Objects`
    would cut by its packed mask at half that at most; `--base <slot>=PROP_Objects` is the choice for one that glows;
  - backs stay off unless the record asks for them, as they double a slot's triangles and light;
  - glass is built opaque, with the warning naming `PROP_Glass`.
- [KNOWN-BUGS.md](../../KNOWN-BUGS.md) KB-108 is narrowed to glass.

**How an agent sees it:** `mapmaker asset show <model>` gives each slot's `alpha` as read and `built` as built, with
its `base` and `route`; a cut-out now reads `MASK` built `MASK` on `PROP_DifOpc_Nrm`, and `mapmaker asset check <model>`
warns only of glass.

**Checked:** `test_model_bases.py` (what a slot gets by default; glass as the example of a base not offered, with the
other warnings held by setting their rows back to `built`; backs built only where asked), `test_model_slots.py`,
`test_compiler_model.py` (a cut-out noted as cut, glass warned) and `test_asset_commands.py` (show and check). The
`bake`, `viewer`, `editor`, `node` and `mapmaking` suites were run for the rest.
