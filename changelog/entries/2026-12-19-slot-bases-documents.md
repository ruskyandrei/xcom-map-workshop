### What a model's slot bases are, written down: contracts, findings and the support table

The documents now say what stage L1d built: which game base each kind of slot is built on, whether by a copy of the
played instance or by the recipe, what a DXT5 texture saves, what the page draws, and which of these the game has
played (only the control's copy) and which are built offline and wait for the game run EXP-196.

- [Contracts](../../research/editor-contracts.md) 26.8: each base (what it draws, its texture parameters and values,
  its route), the recipe's data and export, the table that offers a base and its trial switch, a slot's plan, the
  record's optional `base` and `backs`, the request's `build.slots`, the textures (DXT5 where a base reads an alpha,
  the cutoff mapped onto the masters' folded 1/3, coverage kept down the mips), the backs, the page and the weight;
  section 27 says what the page draws of a slot on its base.
- [ARCHITECTURE.md](../../ARCHITECTURE.md): rows for `material_bases.py`, `material_recipe.py` and `dxt5.py`.
- [Findings](../../research/findings-register.md) F-690 to F-692 and F-697 to F-701: DXT5 colour textures save no
  `CompressionNoAlpha`; small mips at their block's top left; PROP_Glass reads one reflection texture and a fixed
  opacity; the recipe is the control byte for byte; cut-outs; PROP_DifEms_Nrm; backs; BLDG_Enterable by the recipe.
- [The support table](../../research/evidence/asset-library-support.md): a section for the Build's bases, each new one
  "built offline, not yet played", and nothing of them Long War's own.
- [`test_model_bases.py`](../../tools/bake/tests/test_model_bases.py): `material_bases.OFFERED` is held to that
  section, so a game run that plays a base changes the table and the document together.
- [`material_make.py`](../../tools/bake/material_make.py) `keep_coverage`: a small mip's alphas that are equal but for
  float noise (as a box filter of even bars leaves them) are kept or cut whole by the nearer share; before, a soft
  grille cut at 0.5 came out whole at 4 by 4 and 2 by 2, where under half was asked (found by the EXP-196 trial's
  read-back; the stage's writer version, not yet released, is unchanged).

How a user finds it: nothing changes in the editor until EXP-196 plays a base; a slot of a kind not offered says what
it is built as and why (`mapmaker asset show`, the import's notes). How an agent finds it: contracts 26.8, the support
table, and `mapmaker asset show --json` / `check`, whose slot notes name each slot's kind, base and route.

Checked: `run_tests.py repo`; `run_tests.py bake viewer -k model_bases -k dxt5 -k material_make -k asset_page -k cut`
(`test_dxt5.py`'s new case: float-noise runs kept or cut whole, six soft bars kept under half to 1 by 1).
