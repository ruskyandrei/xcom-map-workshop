### The material picker's list: every game material judged for a kind of made piece, by kind

Asset library stage M4, first part: what the look picker's Materials side lists, and its pure rules.

- `POST /materials/offer.json {on, paths?}` ([material_offer.py](../../tools/viewer/material_offer.py), the runner's
  `offer` in [material_index.py](../../tools/viewer/material_index.py), routed in
  [viewer.py](../../tools/viewer/viewer.py)) answers every material of the index judged by the fitness rule for a
  wall, a floor or ground, each with its kind of material (brick, stone, concrete, ... by its name, colour texture,
  tags and package), readable name, repeat, source map, maps, weight, twin and swatch; those not offered last with
  the rule's reason. Computed once an index (about 0.1 s for 5,000 materials) and kept while the index is unchanged.
  With `paths` it judges those alone, for the eyedropper.
- The page's pure rules ([material_side.js](../../tools/viewer/web/material_side.js)): the All, Game and Mine chips
  (Mine says that materials made from pictures are not in the library yet), Tiles only, Favourites only, the setting
  and the find box; the groups (the project's materials first, then one a kind, each one row until opened, and with
  Show them those that can't go there last); a card's line, tags (On game walls, Tiles) and tooltip with where it
  comes from, its repeat, what it shows broken and what it adds to a map; the status line; a sample's texture
  coordinates and the key its picture is kept by.
- The zone rows' pure part ([zone_rows.js](../../tools/viewer/web/zone_rows.js)): `ZONE_ROWS`, the one table of rows
  for each kind (a wall's face surfaces, bands, trims and, under Body, what a break shows; a floor's top and edges
  and its underside; a ground shape's top and sides), which a piece shows by its look's zone table, each row's
  state (named, via its face's surface, the look's own) and its warning in the compiler's words from the server's
  lowering; a material or a mapping set on a zone. [made_materials.js](../../tools/viewer/web/made_materials.js)
  exports `STATUS_WORDS` and `MAPPING_ROLE` for it.
- Contracts: [editor-contracts.md](../../research/editor-contracts.md) section 25a's new subsection on the route.

Checked: `test_material_offer.py` (6 tests: names, kinds, rows, order, paths judged) and the route's test in
`test_material_index.py` (409 before a scan, the list and its kinds, kept, 400 for a bad `on` or paths);
`material_side_test.mjs` (filters, groups, card words, status line, sample coordinates, zone rows, warnings, the
default mapping, and that naming and mapping every zone leaves the piece's shape request unchanged). Measured on a
cache holding 5,025 materials: the list for a wall is 2,954 offered and 738 refused, 1,333 of levels' own left out,
134 ms the first time and 75 ms after, before it is kept.

For agents: the list is what `mapmaker looks material --on` gives by the same rule; the route is for the page.
