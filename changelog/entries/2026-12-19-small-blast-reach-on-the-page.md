### The small blast's true reach drawn in the editor, and the small blast offered

The small blast is counted from a model's sides (one blast at the middle of its collision box, of radius 48 plus the
box's larger half: F-729), and the page now draws it there: in the asset view and round a picked placement, its ring
and the tiles it reaches are where the Build sets it off, at the placement's own scale. With that the small blast is
offered beside the car's and the large one.

- **The routes** ([asset_break_page.py](../../tools/viewer/asset_break_page.py)): `breaks.json` gives the model's
  `footprint` (its collision box as the Build takes it, model_breaks.footprint) and each blast row on it (`onModel`,
  its `blasts` from break_presets.placed_blasts, the compiler's own call, its `reach` from the model's middle, `words`
  saying the radius and how far past its sides as the Build's note does, `beyond`); a draft's check with its
  `collision` answers the rows on the draft's box; `GET /assets/models/<id>/reach.json?scale=x,y,z` gives them at a
  placement's signed scale (a mirror counted). [viewer.py](../../tools/viewer/viewer.py) passes the query.
- **The page** keeps no rule of the reach: the Breaking section draws its ring and tiles from the rows
  ([asset_breaking.js](../../tools/viewer/web/asset_breaking.js), a check's answer moving the ring without wiping a
  notice on the hint line) and says the reach in the warning ([asset_breaks_rules.js](../../tools/viewer/web/asset_breaks_rules.js)
  `blastWarning`); a picked placement asks reach.json once a scale and revision and draws the ring with the map grid's
  tiles it reaches tinted ([model_wreck.js](../../tools/viewer/web/model_wreck.js), `placedRings`, `tilesReached` on
  the grid's origin, [blast_ring.js](../../tools/viewer/web/blast_ring.js)).
- **Offered**: [break_presets.py](../../tools/bake/break_presets.py)'s `OFFERED` gives the small blast as played
  (EXP-201, F-738). Every preset of the table is offered now.
- **For agents**: `mapmaker asset set --help` lists the blasts small, car and large; `mapmaker asset set <id> --blast
  small` builds it with no `break-preset-waits`, and `mapmaker asset check <id>` says its reach on the model in the
  same words (`model-blast`, with `reach` and `beyond`). The skill's
  [models page](../../tools/mapmaking/skill/references/models.md) says so. Contracts 26.7 and 27h, F-729 and the
  architecture table's row are brought up to date.

Checked with the viewer suite's `test_asset_break_page` (a model's footprint and rows, reach.json at scales 2, a
mirror and an uneven one, a draft's collision, bad queries refused), the node test `asset_breaks_rules_test.mjs`
(the warning in the Build's words, `placedRings`, tiles on a grid origin), the bake suite's `test_model_breaks` and
the mapmaking suite's `test_breaking_models` and `test_skill_texts`, and the browser run `breaking`, whose
`check_small` makes models one and three tiles across, checks the asset view's ring against their boxes, places each
at scale 1 and 2 (Snap off, a typed size), and holds each placement's ring radius and middle to the Build's request
compiled from the saved project (`placed_blasts` of its `footprint`). Not seen in the game: EXP-202 sets the drawn
ring against the game's reach.
