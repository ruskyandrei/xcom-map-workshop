### DXT5 textures for a model's alpha, and the table of bases a slot is built on

The asset library's stage L1d, its first step: the texture writer a cut-out or a glow in a colour's alpha needs, and
the one table that says which game base serves which kind of slot and whether a game run has passed it.

- [`dxt5.py`](../../tools/bake/dxt5.py): DXT5 blocks (DXT1's colour block after an alpha block, both alpha modes
  tried a block), every level of any size padded to whole blocks with its texels at the block's top left, threaded
  as `dxt1.encode_mips`; a cut-out's texels kept on their own side of its threshold, a whole code clear of it.
- [`material_make.py`](../../tools/bake/material_make.py) (`WRITER_VERSION` 3): a DXT5 colour texture saves what the
  install's do (no `CompressionNoAlpha`); a cut-out's alpha is mapped so the file's cutoff falls on the masters'
  folded threshold of 1/3 (`cut`), and each mip keeps the first mip's share of kept texels (`keep_coverage`); the
  textures a slot needs on each base (`slot_textures(model, source, plan)`, the glass's one-colour tint), the values
  a base takes (`slot_values`), and a material's textures from two pictures (`picture_textures`, groundwork). Small
  mips are now saved at the block's top left for DXT1 too (version 2 spread a 2 by 2 mip's texels over the block).
- [`material_bases.py`](../../tools/bake/material_bases.py): the bases (`PROP_Objects`, `PROP_DifOpc_Nrm`,
  `PROP_DifEms_Nrm`, `PROP_Glass`, `BLDG_Enterable`), what each reads and draws, `plan(material, slot)` (what a slot
  is built as, with a note naming a base that is not played), and `OFFERED`, the table the game run fills in: only
  the played copy of `PROP_Objects` is offered, so every slot still builds as before.
- [`model_slots.py`](../../tools/bake/model_slots.py): each slot's row says its alpha mode as read and as built, its
  base, route, cutoff and backs; its notes come from the plan. [`model_edits.py`](../../tools/editor/model_edits.py):
  a cut-out, glass or backs built otherwise than the file draws them is a warning (`model-slot-opaque` names the base).

Checked: [`test_dxt5.py`](../../tools/bake/tests/test_dxt5.py) (every level of a square and a long rectangle read by
dxt5's decoder, PIL's and one written bit by bit in the test, down to 2 by 2, 1 by 1 and 8 by 1; hard and soft
alphas; a cut-out's texels against noise round the threshold; coverage down the chain within 0.06 for a painted
grille and a soft disc at cutoffs 0.33 and 0.5, where box filtering alone drifts by 0.28); `run_tests.py bake -k slot
-k material -k model_build -k dxt`, `editor -k model`, `viewer -k asset`, `mapmaking -k asset`.

Agent use: `mapmaker asset show` and `check` print each slot's row, which now carries its kind as read and as built
and its base; the compile's warning `model-slot-opaque` names the base a cut-out or glass slot waits for.

Known gaps: no base but the played control is offered until EXP-196 plays them; the Build's writer of the other
bases, backs and the page follow in the next commits.
