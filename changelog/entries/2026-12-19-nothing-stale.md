### Nothing stale: each change to an asset or the game goes stale where it is read, and nowhere else

A new test, [test_nothing_stale.py](../../tools/viewer/tests/test_nothing_stale.py), holds a table of eleven changes
under a built project (a model's file imported again, its collision boxes edited, its breaks changed, its wreck's file
imported again, a bound material's picture replaced and its repeat changed, a game material's map changed on disk,
another install, the material index made again, and two unrelated edits) against each reader: the Build's staleness,
which Play, Install and the map maker's proof take, the page's baked light, Bake preview's kept result, the page's
card pictures and the weight table's kept forecasts. Each change makes its readers stale and no other; a warm cache
builds what a cold one builds, an unrelated change makes nothing again, and a related one makes only what it changed.
What it found, fixed:

- **Bake preview** ([bake_preview.py](../../tools/viewer/bake_preview.py)) baked a model bound to a material from
  pictures in its file's own material: the draft's edits were put on every asset captured with it, so the material was
  captured unreadable. They are now the model's alone. Its kept result was also found again after the bound material's
  picture or glow changed, or the install's blank stage did: its key now holds the bound materials' textures and
  values and the blank stage's SHA-256 (a repeat changed is no new bake: a slot takes its model's mapping). A material
  saved while a bake is prepared is 409 `asset-changed`.
- **The page's pictures** ([asset_page.py](../../tools/viewer/asset_page.py),
  [look_writes.py](../../tools/viewer/look_writes.py), [models_tab.js](../../tools/viewer/web/models_tab.js),
  [saved_look_wiring.js](../../tools/viewer/web/saved_look_wiring.js)): a model's card and a look's sample were kept
  by the model's own content or the look's revision, so a material they show saved since left them as they were. The
  listings give each row a `drawn` key of its content and the materials it shows, which the cards are kept by.
- **Placed models in the open map** ([model_wiring.js](../../tools/viewer/web/model_wiring.js),
  [app.js](../../tools/viewer/web/app.js)): a slot's page material kept its first id, so a bound material saved in the
  material view was not drawn until the page was reloaded. A bound slot's material id now ends with the material's
  content, and a material's save reads the models bound to it again and draws their placements anew.
- **The map maker's proof** ([map_runs.py](../../tools/mapmaking/map_runs.py)) told the workspace's materials from
  pictures from the game's by their kind, so a material from pictures changed since a build was `stale-materials`,
  "game materials from maps that changed", and `mapmaker check build` did not warn of it. It is now `stale-assets`,
  naming it, as a model is ([test_stale_pictured_proof.py](../../tools/mapmaking/tests/test_stale_pictured_proof.py)).

The contracts ([editor-contracts.md](../../research/editor-contracts.md)) record the bake key's `materials` and
`stageMap`, the listings' `drawn` and a bound slot's material id; the skill's
[models.md](../../tools/mapmaking/skill/references/models.md) says a material from pictures makes a build stale.
An agent sees it as `stale-assets` from `mapmaker check build` and every check of a run of that build.

Checked with the viewer suite's `-k nothing_stale`, `-k bake_preview` and the asset, look, material and model tests,
the node suite (a new [card_pictures_test.mjs](../../tools/viewer/tests/card_pictures_test.mjs)) and the mapmaking
suite's `-k stale_pictured`, `-k placed_models` and `-k skill_texts`. Known gaps: a model's card is kept by the whole
content of the materials it shows, so a bound material's repeat or name redraws it though the picture is the same;
Play and Install are held by the one judgement they share, read in their code, not run here.
