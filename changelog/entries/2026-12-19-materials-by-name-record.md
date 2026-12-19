### A made piece's record names a game material on each of its zones (project schema 24, prefab schema 12)

The asset library's stage M2, second half, item 1: the record, its one rule on every side, and the compiler's reading
of it.

- **The record** ([made_materials.py](../../tools/viewer/made_materials.py), its page twin
  [made_materials.js](../../tools/viewer/web/made_materials.js), both held to
  [made_material_cases.json](../../tools/viewer/tests/made_material_cases.json)). On a free-form piece only, beside its
  `mapping` and `sides`: a wall's face names its `surface` and, apart, its `band` (the first of its face's slots, the
  band a look splits at its foot) in its `sides` entry `{base?, surface?, band?}`, `base` being what the face shows (a
  letter or `{look, side}`, the values `sides` held before, which keep working as they were); `materials` holds a
  wall's `trim`, a floor's or roof's `top` (with its edges) and `underside`, a ground shape's `top` (with its sides).
  A zone is `{material: {game: "Package.Group.Name"}, mapping?}`. A material from pictures (`{asset, revision}`) is
  reserved: its shape is checked and the zone keeps its look's material with the reason; so do the zones not offered
  yet (`inside`, F-601; `caps`, `ends`, `edges`, `sides`).
- **Schemas**: project 24 ([compiler.py](../../tools/editor/compiler.py), [projects.py](../../tools/viewer/projects.py),
  [project.js](../../tools/viewer/web/project.js)) and prefab 12 ([prefabs.py](../../tools/viewer/prefabs.py),
  [prefabs.js](../../tools/viewer/web/prefabs.js)), with the twin constants; an older document changes nothing and
  reads as before. The prefabs' check and the page's `validAdded` ask the record's rule.
- **The slots of a zone** ([made_zones.py](../../tools/bake/made_zones.py), page twin
  [made_zones.js](../../tools/viewer/web/made_zones.js), [made_zone_cases.json](../../tools/bake/tests/made_zone_cases.json)
  from the catalogue's recipes): the slots the look already draws that zone in, no slot made (the plan's section
  35); a slot two zones draw in goes to the first, the other warned of. The looks' listing carries each look's table
  ([looks.py](../../tools/bake/looks.py) `zones`).
- **The compiler** ([zone_edits.py](../../tools/editor/zone_edits.py), a compiler family; [made_edits.py](../../tools/editor/made_edits.py)):
  a named zone goes on its slots as the copy's `materialSlots` rows, a fracturing piece's `DestroyedMaterials` entry
  the material's own twin where the game's maps give one, else none (F-592, F-599); a material the fitness rule
  refuses or does not know, one no map holds, and every one where the cache has no index, is left off with a warning
  naming the piece, the zone, the material and the reason, the record kept. A zone is mapped by its own mapping, the
  piece's, or a tiling material's repeat aligned to the world; a wall's face zone by its slots (`slotMapping`, which
  [frac_wall.py](../../tools/bake/frac_wall.py) maps over the zone's own height, so a fit across fits a band at the
  wall's foot), checked by [free_form.py](../../tools/bake/free_form.py). The report's `namedMaterials` has a row a
  zone. The table of materials is the Build's capture or one taken from the library's cache
  ([material_source.py](../../tools/bake/material_source.py) `capture`, `choose_named`).

Checked: `run_tests.py editor -k test_compiler_zones -k test_compiler_free -k test_compiler_generated -k
test_compiler_effects`, `viewer -k test_made_materials -k test_prefabs -k test_projects -k twin`, `bake -k
test_made_zones -k test_looks`, `node -k made_materials -k made_zones -k project_`, `repo`.

Known gaps: the Build does not yet give the rows their sources (the next commit); the page does not draw them yet.

Agent use: the record is what a map maker's generator and change list will write (the map maker's part follows);
an agent sees a zone left off in `mapmaker check project`'s compile warnings (`material-refused`, `material-unknown`,
`material-missing`, `materials-not-scanned`, `zone-empty`, `zone-shares-slot`).
