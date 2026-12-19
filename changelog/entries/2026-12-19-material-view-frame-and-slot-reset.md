### The material view frames its samples beside the panel, and a model's slot shows Reset at once

Two things the asset library's closing review found in the material view and the asset view:

- **Frame (F) in a narrow window.** At 800 wide the samples were framed in the middle of the whole view, so the
  panel covered their right side. Frame now fits them to the part of the view the panel leaves: every corner of the
  samples, in perspective, within nine tenths of it ([material_view_rules.js](../../tools/viewer/web/material_view_rules.js)
  `framedView`, used by [material_view.js](../../tools/viewer/web/material_view.js)); a wide window with no panel
  frames them as before.
- **A model's slot saved bound to one of your materials, then Reset.** The slot kept drawing the bound material until
  the model was saved. The model's page record now gives the file's own material beside the bound one
  (`slots[k].own`, [asset_page.py](../../tools/viewer/asset_page.py)), and
  [asset_slot_materials.js](../../tools/viewer/web/asset_slot_materials.js) draws it at once; the Reset button's tip
  and the hint no longer say it is drawn once saved. Undone, the bound one is drawn again.
- Contracts: the model page record's `own` and Frame's rule ([editor-contracts.md](../../research/editor-contracts.md)).

Checked with the node test `material_view_test.mjs` (the samples within the part left, a wide view as before), the
viewer suite's `test_material_page` (the bound slot's `own` is the material an unbound slot is drawn in), and the
`material-view` browser run: at 800 by 700, Frame leaves no sample under the panel (failing before the fix: the
samples reached 674 where the panel starts at 488), and a slot saved bound and Reset is drawn in the file's own at
once, undone in the bound one (failing before the fix).

Agent use: `mapmaker shots asset <id>` takes its pictures from the battle camera and the samples' near cameras, not
Frame, and is unchanged; the slot's binding is read and set as before (`mapmaker asset set <id> --material <slot>=<material>|file`,
the model's PUT); the page record's `own` is the editor's to draw with.
