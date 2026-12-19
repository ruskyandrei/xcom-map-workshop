### The material picker's list carries the user's materials made from pictures

The picker's list (`POST /materials/offer.json {on}`) now gives `mine` beside the game's rows: each material of the
user's assets folder made from pictures, judged for the kind of piece by the Build's own table of the use's base, with
its kind (from its surface), how it repeats, its repeat, the mapping a zone takes by default, the zone entry that names
it, its sample and its weight once a map ([material_offer.py](../../tools/viewer/material_offer.py) `mine`,
[material_index.py](../../tools/viewer/material_index.py) `offer`, [viewer.py](../../tools/viewer/viewer.py)). The
picker's Mine chip, which will show them, is the next stage's: nothing new is drawn yet.

A zone's row in the piece panel names a material from pictures by its name, from the zones answer's row, and says
"your material, from pictures" ([zone_rows.js](../../tools/viewer/web/zone_rows.js) `asset`,
[zone_rows_wiring.js](../../tools/viewer/web/zone_rows_wiring.js)); before, such a row had no name.

The contracts' section on materials made from pictures is 27g now (the asset view's light took 27f when the two
branches met); it gains the list's form.

**How it was checked**: `viewer -k test_material_offer` (8, two new: each judged with its repeat, zone form and
weight; a use whose base is not offered refused in the Build's words), `-k material_index` (26), `-k material_page`
(9); `node` (96 files; `material_side_test.mjs` names a band naming a material from pictures by its asset and label).

**Agents**: no command changes; the route's `mine` is in contracts section 27g for the stage that switches the chip on.
**Known gap**: with `paths` (the eyedropper) the route gives no `mine`.
