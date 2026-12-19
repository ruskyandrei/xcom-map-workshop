### The page draws materials from pictures, and their weight is forecast once a map

- **The page.** A zone of a made wall, floor, roof or ground shape that names a material from pictures is drawn in
  the Game look with the exact mip blocks the Build writes: the zones' answer (`POST /materials/zones.json`) now names
  it by the store's live capture ([`material_page.Live`](../../tools/viewer/material_page.py), through
  [`material_index.py`](../../tools/viewer/material_index.py) and
  [`zone_edits.page_answer`](../../tools/editor/zone_edits.py)), and
  [`made_zone_wiring.js`](../../tools/viewer/web/made_zone_wiring.js) reads the material's page record into the
  scene's tables. The piece panel's read-only line names it by its name
  ([`made_materials.js`](../../tools/viewer/web/made_materials.js) `zoneLine`: `Materials: face 1's band Blue dado
  (blue-dado).`). A model's slot bound to one is drawn in it ([`asset_page.py`](../../tools/viewer/asset_page.py)
  `model`, `slots[k].bound`). No new window, panel or control.
- **Routes** (reads only, [`material_page.py`](../../tools/viewer/material_page.py) behind
  [`viewer.py`](../../tools/viewer/viewer.py)'s `handle_assets`): `GET /assets/materials.json`,
  `GET /assets/materials/<id>.json` (its fields, pictures as read and as built, uses, default mapping, page material
  and textures, weight) and `GET /assets/materials/<id>/sample.png`. Contracts: [section 27f](../../research/editor-contracts.md)
  (new) and section 25a (a zone may name one; the page's answer's slots).
- **Weight.** [`material_weight.py`](../../tools/viewer/material_weight.py) weighs a material's textures and instance
  by model_weight's rule, once a map however many pieces and slots name it, with each smaller size's memory and disk
  (`card`). [`asset_weight.forecast_box`](../../tools/viewer/asset_weight.py) adds a row of kind `material` for each one a
  document names, and a model's slot bound to one no longer counts the file's own textures.
- **Where.** [ARCHITECTURE.md](../../ARCHITECTURE.md) has rows for the new modules (picture_file, material_pictures,
  material_assets, custom_materials, custom_zones, material_weight, material_page) and names picture_file as the one
  reader of pictures.
- **How it was checked.** `viewer -k test_material_page` (9 tests: the listing and record; every texture's DDS the
  Build's exact blocks with its sides; the sample; a missing one's 404 and the live capture; the zones' answer naming it
  on a wall's band with its label and fitted mapping; a model's bound slot drawn in it; who names it; its card and each
  smaller size; a document counting it once and the forecast box's row and missing id; the three routes on a real
  server). Also `viewer -k guard`, `-k contract`, `-k routes`, `-k material_index`, the `node` suite (91 files) and the
  `repo` suite.
- **For agents.** The routes are reads an agent can make of a running editor; the map maker's commands come in the
  next commit on this branch.
- **Known gaps.** The page's drawing in a browser is checked by the trial's headless look, not by a browser test of
  its own.
