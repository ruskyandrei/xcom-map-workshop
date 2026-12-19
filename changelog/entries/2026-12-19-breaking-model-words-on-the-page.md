### The page says how a placed model breaks, and takes its hit points

Where a placed model's asset breaks, the editor no longer says it stays whole:

- The asset's page record and its listing row carry its `breaks` and their words
  ([asset_page.py](../../tools/viewer/asset_page.py), from [asset_breaks.py](../../tools/viewer/asset_breaks.py)
  `describe`: its hit points, what it leaves, its presets, a blast named with its radius in tiles and the warning to
  keep it from the squad's start and objectives); the placed model takes them
  ([model_wiring.js](../../tools/viewer/web/model_wiring.js)).
- The Durability row ([durability.js](../../tools/viewer/web/durability.js)) takes a breaking model's hit points as a
  prop's (its default the asset's; Custom or Indestructible over it, saved as the placement's `durability`) and says
  what it does; a model whose asset stays whole says so and how to make it break.
- The selection's Destructible line ([selection.js](../../tools/viewer/web/selection.js)) says the same, and a group
  that breaks together ([groups.js](../../tools/viewer/web/groups.js)) counts a breaking model as a breakable piece of
  it.

Checked with the node `durability` test (a whole model's row and words, a breaking one's kind, default and words, none
of which says it stays whole), the whole node suite (91 files), and the viewer suite's `test_asset_breaks` (the page
records).

Agent use: the same words come from `mapmaker asset show` (a following change of this stage) and the asset's JSON at
`/assets/models/<id>.json` (`breaks`, `breaksWords`).
