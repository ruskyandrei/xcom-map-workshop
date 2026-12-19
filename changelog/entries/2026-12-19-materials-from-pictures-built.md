### Materials from pictures named on made pieces and model slots, and built

- **Naming.** A made wall's face surface or band, its trim, a floor's or roof's top and underside and a ground shape's
  top may name a material from pictures, `{material: {asset, revision}}`, as they name a game one
  ([`made_materials.py`](../../tools/viewer/made_materials.py) and its page twin
  [`made_materials.js`](../../tools/viewer/web/made_materials.js), on the shared cases): the `custom-material` warning
  is gone. The compiler ([`custom_zones.py`](../../tools/editor/custom_zones.py), from
  [`zone_edits.py`](../../tools/editor/zone_edits.py)) judges each by the build's capture of it: one not captured
  (missing, newer, damaged, or a compile given no assets) is left to the look with `custom-material-missing`, naming
  the material and the remedy; one whose use's base is not offered with `custom-material-use`; a record naming an
  older revision is built from the library's and noted. A model's slot bound to one
  (`slots[k].material: {asset, revision}`) is planned from it ([`model_edits.py`](../../tools/editor/model_edits.py)
  `bound_slots`; `model-slot-material-missing` where it was not captured). The build's capture
  ([`asset_pins.py`](../../tools/viewer/asset_pins.py)) takes the materials a document's zones name and those its
  models' slots name, so a material saved since makes a build stale.
- **Base per use, and why.** Every use (a wall, a floor or roof, a ground shape, a model's slot) is built on
  `PROP_Objects` by the recipe ([`material_pictures.py`](../../tools/bake/material_pictures.py) `USE_BASES`). EXP-196
  drew a material from pictures on made pieces on `PROP_Objects` (copied) and on `BLDG_Enterable` (recipe) alike
  (F-746), and the recipe draws as the copy (F-740); `PROP_Objects` reads per-texel shine and glow through the packed
  mask, while `BLDG_Enterable` reads one shine value and no glow and brings twice the objects into a map that lacks it.
  Both draw the piece's own coordinates. `BLDG_Enterable` stays built, not offered.
- **What a broken wall shows.** A material from pictures gets no destroyed entry: a broken wall keeps it, as an empty
  entry keeps a named game material (F-590, EXP-193's C8A and C8B). The donor's entry is never left (F-599).
- **The Build.** [`custom_materials.py`](../../tools/bake/custom_materials.py) writes each material's textures once a
  map for each content and size, and one instance a base, in the made pieces' `Materials` group
  ([`model_writer.material_group`](../../tools/bake/model_writer.py)), from names and values on PROP_Objects' master
  (`material_recipe.instance_data`), its physical material its surface's (stone, brick, plaster, concrete and tile
  Masonry; sand, dirt and earth Dirt; gravel, metal, wood, glass, cloth, asphalt, foliage, water and alien their own).
  [`frac_walls.named_slots`](../../tools/bake/frac_walls.py) points the slots at it; a model's bound slot takes the same
  instance. On a map other than URB_Bar the staging brings the master
  ([`wall_faces.skin_donors`](../../tools/bake/wall_faces.py)) and the physical material
  ([`transplant._bring_phys`](../../tools/bake/transplant.py)). The manifest's `nativeCopies.customMaterials` lists
  what was written, and the measured weight ([`model_weight.py`](../../tools/bake/model_weight.py)) counts it once
  as a `material` asset. A zone's own mapping wins; else the piece's; else the material's repeat aligned to the world,
  fitted once across where it repeats along only (a dado at the face's foot).
- **Known bug.** KB-107 (a model's slot bound to a library material built with the file's own) is fixed and taken out
  of [KNOWN-BUGS.md](../../KNOWN-BUGS.md). A slot naming a game material is still built with the file's own, as its
  note says.
- **How it was checked.** A real quick build on the install's URB_Bar read back slot by slot
  (`bake -k test_custom_materials`, 8 tests: one instance and three textures written once for two walls and a model;
  the faces' slots naming it, their destroyed entries empty, the donor's other slots as they were; the instance a
  recipe of PROP_Objects' master with PM_Masonry, EmsValue 0, its textures the material's at 256 by 128, DXT1, the
  normal map linear in the world normal group; the model's slot the same instance; its weight measured once; a build
  naming none byte for byte the build given no assets). The compiler: `editor -k test_compiler_pictured` (5) and
  `editor -k zones` (20). A fixed edit naming no material from pictures (a model, two walls, one naming a game
  material) built to the same SHA-256 of the staged map and of the output with this commit's tools and with the
  commit before's. Also `bake -k model` (152), `bake -k frac`, `-k transplant`, `-k material`, `-k wall_faces`,
  `viewer -k asset` (109), `viewer -k made_material`, `editor -k model`, `editor -k test_build` (156), `node`'s
  `made_materials_test.mjs`.
- **For agents.** `mapmaker check project` and `build` say what the compile says (the warnings above); the map
  maker's commands to make and name a material come later on this branch.
- **Known gaps.** No game run yet: EXP-199 is to play it. The page does not draw a material from pictures until the
  page's commit later on this branch.
