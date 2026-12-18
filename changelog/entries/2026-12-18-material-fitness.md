### Whether a game material can be offered on a kind of made piece

The first half of the asset library plan's stage M2: from a material's index entry alone,
[material_fit.py](../../tools/viewer/material_fit.py) `fitness(entry, use)` says whether it can be offered on a made
shape (`plain`), a made wall, breakable floor or roof (`fracturing`) or a ground shape (`ground`): refused with its
reason, unknown, or offered with its evidence (played, measured, inferred), its default world repeat and tiling, notes
on what a piece in it shows (cut-out, see-through, two-sided, unlit, painted, no repeat to tile by, a band) and, on a
fracturing piece, the destroyed material a break shows (its twin, else none). It refuses only what would draw wrong in
the game: no map holds it, a map's own instance, no copy can be brought, no shaders for the meshes' vertex factory, a
failed run, and a root without `bUsedWithStaticLighting` on a lightmapped piece (F-594). `table` and the module's
command count an index.

- [material_rows.py](../../tools/viewer/material_rows.py): an entry carries its root's `usage`; the index's format is
  version 2 ([material_scan.py](../../tools/viewer/material_scan.py), the fingerprints written again), so a cache's
  index is made again by the next Cache everything or `mapmaker looks material --scan`.
- [The evidence](../../research/evidence/asset-library-m2-fitness-2026-12-18.md) with
  [its numbers](../../research/evidence/asset-library-m2-fitness-2026-12-18.json): of 5,025 game materials 2,954 are
  offered on each use, 1,906 refused, 165 unknown (F-595); what predicts use on a fracturing piece (F-594).
- [ARCHITECTURE.md](../../ARCHITECTURE.md) has its row; [the contracts](../../research/editor-contracts.md) section 25
  the version and the form.

Checked: [test_material_fit.py](../../tools/viewer/tests/test_material_fit.py) (16 tests on entries written in the
index's form, and one the index makes from a made-up map); `run_tests.py viewer -k material`; the table over a
scratch index of the install.

Known gaps: the static lighting refusal is read from the code and the maps, not seen in the game (EXP-193 puts such a
material on a wall); a ground shape is offered what a plain piece is, its repeat the index's over all uses (F-463).

Agent use: nothing an agent calls changes yet; `mapmaker looks material` shows the same entries. The second half of
M2 offers materials per piece through this function.
