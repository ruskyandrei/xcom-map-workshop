### Documents for game materials named on made pieces' zones

The asset library's stage M2, second half, item 8: what the record, the compiler, the Build, the page and the map
maker do with a game material named on a zone, written where each is looked up.

- [The contracts](../../research/editor-contracts.md): section 4 names project schema 24 (prefab 12); a new section
  25a gives the record and its zones per kind (a face's entry in `sides`, `materials.trim`, a slab's `top` and
  `underside`, a ground shape's `top`, the zones not offered yet), the slot table, the compiler's codes, the rows'
  `DestroyedMaterials` rule and the mapping's order, the manifest's `namedMaterials`, the page's routes
  (`POST /materials/zones.json`, `/materials/records.json`) and test hooks, and the map maker's operation and
  commands; section 25's paragraph on the first half's hook says the compiler writes it now and a row never keeps
  its donor's destroyed entry.
- [ARCHITECTURE.md](../../ARCHITECTURE.md): rows for `made_materials`, `made_zones`, `zone_edits`, `build_materials`
  and `made_zone_wiring`.
- [The findings register](../../research/findings-register.md): F-650 (hyphens in the game's material names), F-651
  (a face's band, its height per look: 192 on 92 looks, other heights on 46, none on 206), F-652 (zones that share a
  slot), F-653 (built offline; older projects as before), F-654 (EXP-195's trial on a day map), F-654 in the open
  list.
- [The evidence file](../../research/evidence/asset-library-support.md): what each zone offers since this stage, what
  is built and played, and what EXP-195 is to settle.
- [zone_edits.py](../../tools/editor/zone_edits.py)'s docstring names `page_answer` and the trim's rule.

Checked: `run_tests.py repo`.

Agent use: the map maker's own texts (SKILL.md and references/pieces.md' "Game materials by name") came with its
change; these are the editor's own documents.
