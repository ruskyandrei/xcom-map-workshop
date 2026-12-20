### The browser runs drive a material's and a saved look's cards, and a wall's trims through a prefab, Match and Save

What the asset library's closing review found no browser run drove is now driven, each in the run that owns its
window:

- **A material's card on the Open window's Assets side** (the `material-view` run,
  [browser_material_view.py](../../tools/viewer/tests/browser_material_view.py) `check_material_cards`): Duplicate,
  Rename (its id kept), Delete, Restore from the Deleted chip and Export (a `.zip` bundle), on a copy of a material
  the run made, and the line under the Materials chip its own.
- **A saved look's card** (the `looks` run, [browser_saved_looks.py](../../tools/viewer/tests/browser_saved_looks.py)
  `check_open_and_restore`): Restore from Deleted (its name and choices back) and Open (the look read only in the
  look window, its two faces' pictures and what it sets).
- **A made wall's per-face trims** (the `materials` run's `wall-body`, [browser_wall_body.py](../../tools/viewer/tests/browser_wall_body.py)
  `check_trims_kept`): kept in a prefab made of the wall, through Match (face 2 shown as face 1's side and matched
  again) and in the project the page saves, read back from the server; its copy and paste (the duplicate) kept them
  already.

Checked: the three runs pass (`--all --runs material-view`, `looks`, `materials`, on the test ports). No tool changed:
the actions behaved as their contracts say.

Agent use: none changes: these are the editor's own windows, the user's; an agent's own assets are listed, shown,
deleted and exported with `mapmaker asset list|show|delete|export`, and a wall's trims read with `mapmaker inspect`,
as before.
