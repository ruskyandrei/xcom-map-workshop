### Models that break, in the editor: the Breaking section, the Wreck view and a placement's wreck

A model of the user's library can now be set to break from the editor itself, as mock design 7A draws it (asset
library stage B2). The record, the store's rules, the Build and `mapmaker` were already there (stage B1); this is
the page's side, and the routes it asks.

- **The asset view's Breaking section** ([asset_breaking.js](../../tools/viewer/web/asset_breaking.js), its pure rules
  [asset_breaks_rules.js](../../tools/viewer/web/asset_breaks_rules.js)), closed when a model opens, its state on its
  head: what is left (stays whole, leaves nothing, leaves a wreck), the wreck picked from a pop-over of the user's
  models with the store's refusals said on the cards (this model, one that breaks itself, a later revision) and never
  picked, hit points with their tip, the effect and blast presets, burns first, the baked shadow (Kept or None, as
  `breaks.bakedShadow`), Play (Space) and the weight the wreck and the presets add to a map. Only the presets
  `break_presets.OFFERED` offers can be picked; the others are named apart as not available yet, so switching one on
  in that table is all it takes. While the section is open the blast's rings stand on the stage in a new ember
  colour (`--ember` in [style.css](../../tools/viewer/web/style.css), [blast_ring.js](../../tools/viewer/web/blast_ring.js))
  with the tiles they reach tinted; the warning never refuses. A model that is another's wreck is told so before
  any save and offered no break. Every change is a draft edit of the asset: an undo step, saved with Save
  (`breaks` in [asset_writes.py](../../tools/viewer/asset_writes.py) EDITABLE), and its baked shadow part of a Bake
  preview's inputs ([asset_bake_rules.js](../../tools/viewer/web/asset_bake_rules.js)).
- **The Wreck view** ([asset_wreck_view.js](../../tools/viewer/web/asset_wreck_view.js)), a row of the Views list
  (Shift+K) while the model leaves a wreck: the wreck over the whole model (an outline or faint), the model's own
  offset to its wreck moved, turned and sized with the view gizmo and a size handle under the Snap rule, written to
  `breaks.wreckOffset`; the tiles and cover of the wreck where it stands, or of the whole model, on the floor and in
  words.
- **The routes** ([asset_break_page.py](../../tools/viewer/asset_break_page.py)): `GET /assets/models/<id>/breaks.json`
  (which models may be its wreck and why not, the presets as rows, the hit point range, the shadow words, what each
  effect weighs), `POST` the same to check a draft as a save would (and forecast its wreck's tiles), and
  `GET /assets/presets.json`. The store's rule of references is split for it
  ([asset_breaks.py](../../tools/viewer/asset_breaks.py) `wreck_refusal`, `users_refusal`), so the page holds no rule
  of its own; `asset_page._wreck_tiles` takes a draft.
- **A placement in the map view and the prefab builder** ([model_wreck.js](../../tools/viewer/web/model_wreck.js)): its
  Model section says how it breaks and names its presets, with Open the asset and Show the wreck (the wreck at the
  placement's pose, signed scale and offset; the map is not changed); its blast's rings while it is picked. Its
  Durability row ([durability.js](../../tools/viewer/web/durability.js)) shows Default with the asset's hit points and
  what Default, Custom and Indestructible mean; a model that stays whole says so and opens its asset.
- **For agents**: `mapmaker shots asset <id> --wreck` ([asset_pictures.py](../../tools/mapmaking/asset_pictures.py))
  takes the Wreck view (`wreck.png`, with the offset and the tiles' counts in shots.json); the skill's
  [models page](../../tools/mapmaking/skill/references/models.md) says when to use it. The test hooks are
  `viewer.assetView.info().breaking`, `viewer.assetView.setWreck(on)` and `viewer.modelWreck.info()`.
- Contracts section 27g (new) and a line of 24a ([editor-contracts.md](../../research/editor-contracts.md)); the
  [architecture](../../ARCHITECTURE.md) table's row and the asset view's lifetimes.

Checked: the node suite's [asset_breaks_rules_test.mjs](../../tools/viewer/tests/asset_breaks_rules_test.mjs) (hit
points typed and the wreck's offset held to the store's and the Build's own rules by shared cases,
[break_cases.json](../../tools/viewer/tests/break_cases.json); presets offered and apart; the ring's tiles; the words),
the viewer suite's [test_asset_break_page.py](../../tools/viewer/tests/test_asset_break_page.py) (the shared cases on
the Python side, the choices and their refusals, a draft checked and its wreck's tiles moved by its offset) and
`test_asset_breaks`, the map maker's `test_asset_pictures` and `test_skill_texts`, and a browser check,
[browser_breaking.py](../../tools/viewer/tests/browser_breaking.py) (`browser_smoke.py --only breaking`, its own run in
`ALL_RUNS`): a model set to leave a wreck from the pop-over with both refusals shown, hit points, the presets offered
and apart, a blast with its ring and warning, burns first, the baked shadow, Play, the Wreck view's tiles of both, the
wreck moved by the gizmo with Snap off and on, undone and sized, saved and opened again, the wreck's own model offered
no break; placed in the map with its words, Durability row, ring and Show the wreck, a whole model's row opening its
asset; placed in the prefab builder with Show the wreck; and where an install is set the project built quick and its
map read back (the destructible actor at the hit points set, no static shadow, the wreck's mesh made at the offset
set, the blast's actions and its burning turn). Pictures at 1280, 1024 and 800 wide were compared with the mock.

Known gaps: Tactical Preview's cover before and after the break is not offered (it reads the built grid, and no
Build makes a grid of the map after the break). Play draws only the particle systems the open map's export has, and
names the others. No effect preset is offered yet, so the effect list holds None until a game run has shown one. Not
seen in the game.

Agent use: an agent sets a break with `mapmaker asset set` as before and now sees it with `mapmaker shots asset <id>
--wreck` (help in `mapmaker shots asset --help`); in the editor, the Breaking section's head and words and the Wreck
view's row say the same, and the browser check's hooks read each part.
