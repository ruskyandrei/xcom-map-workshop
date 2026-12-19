### A made wall's inside faces take a game material by name

The faces a break shows inside a made wall (the jambs and sills round a hole: its look's interior slot) are a zone
the editor offers now, as the faces and the trim are: `inside` moved from `LATER` into `ZONES` for a wall in
[made_materials.py](../../tools/viewer/made_materials.py) and its page twin
[made_materials.js](../../tools/viewer/web/made_materials.js). The Build had them black, which is why the zone was
left to the look (F-601, F-781); it now lights them as the game's walls are lit there (F-830, F-831:
[the relight's change](2026-12-19-made-inside-faces-lit-as-the-games.md)), and EXP-195's grown map relit with that
rule gives a wall naming grass on them its sun in 96% of the inside texels turned to it.

- The zone keeps its look's own mapping (a mapping of its own is refused with that reason, as a trim's); it goes on
  the look's interior slot with the material's damaged twin where the game has one
  ([zone_edits.py](../../tools/editor/zone_edits.py), unchanged but for its note).
- The panel's "Inside: what a break shows" row under the Body fold has its Choose… and reset now
  ([zone_rows.js](../../tools/viewer/web/zone_rows.js): no rule of its own, only its words for a mapping and for the
  floor's row, which stays off).
- A floor's or roof's `inside` stays not offered: the game's floors and roofs read have no inside faces of their own.
- Agents: a change list's `material` operation (`mapmaker patch apply`), the generators' `materials={'inside': path}` (map_doc,
  prefab_doc, [piece_sources.zoned](../../tools/mapmaking/piece_sources.py)) and the
  [skill's pieces page](../../tools/mapmaking/skill/references/pieces.md) name the zone; `mapmaker check project`
  no longer warns `zone-not-offered` for it, and `mapmaker inspect` names its material.
- Documents: the contracts' section 25a, the support table of
  [asset-library-support.md](../../research/evidence/asset-library-support.md), F-830.

Checked: the shared cases [made_material_cases.json](../../tools/viewer/tests/made_material_cases.json) (a wall's
inside named and read; a floor's left), `test_made_materials`, `test_compiler_zones` (the inside on slot 5, no
mapping of its own), `test_named_materials`, `material_side_test.mjs`, `made_zone_drawing_test.mjs`;
`browser_material_pick.py` expects the row settable (run with the browser smoke's materials run). Not played: EXP-200's
trial names grass on a wall's inside (F-834).
