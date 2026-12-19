### A placed model is drawn, placed and edited in the map view and the prefab builder

- **Drawn in its own mesh and textures** ([model_wiring.js](../../tools/viewer/web/model_wiring.js),
  [made_models.js](../../tools/viewer/web/made_models.js)): a made piece of kind `model` is a piece of its own, no
  longer its donor (KB-143 fixed and taken out of [KNOWN-BUGS.md](../../KNOWN-BUGS.md)). Its record is read once a
  page, its mesh at scale one fetched once by digest and each signed scale made from it on the page (one geometry for
  each asset and scale), its slots' materials and textures put in the scene's tables by id. Until its files come it
  is its box; a model whose asset is missing is a dashed, hatched box at its last known bounds, picked, moved, copied
  and deleted as any piece, its reference kept through save, copy, undo and prefabs. A project's models are read while
  the map's pieces load ([project_open.js](../../tools/viewer/web/project_open.js) `startModels`); a prefab that holds
  one draws it in its card and on the pointer from its asset ([prefab_place.js](../../tools/viewer/web/prefab_place.js)).
- **The Add panel's Models tab** ([models_tab.js](../../tools/viewer/web/models_tab.js), [index.html](../../tools/viewer/web/index.html)),
  design 3A of the asset library's mock designs: the user's models with pictures the page draws (their batch let go
  after, as Cache everything's), size in tiles and storeys, triangles, tags, placements (×N) and a star; the find box,
  a tag, Favourites and In this map (In this prefab in the builder); the cards at the panel's large size. A row puts
  the model on the pointer with the placement banner, a click places it (one undo step), Esc stops; a map with no
  plain piece to copy says why. An empty library says in one line that `mapmaker asset import` brings one in.
- **Its section of the piece panel** ([model_panel.js](../../tools/viewer/web/model_panel.js), [selection.js](../../tools/viewer/web/selection.js)):
  its name and revision, its size, triangles, collision and light, whether its asset changed since the last Build,
  the line that a size or a mirror of its own adds a mesh, and a missing model's box and chip. Durability says a model
  has no hit points ([durability.js](../../tools/viewer/web/durability.js)); a group that breaks together says its
  models don't break with it ([groups.js](../../tools/viewer/web/groups.js)).
- **Its controls**: Size (H) writes `generated.scale`, never `sizeBy` ([size_tool.js](../../tools/viewer/web/size_tool.js));
  Mirror turns one factor's sign ([made_mirror.js](../../tools/viewer/web/made_mirror.js), cases in
  [made_mirror_cases.json](../../tools/viewer/tests/made_mirror_cases.json) `models`, built by the Build's rule in
  [test_made_mirror.py](../../tools/viewer/tests/test_made_mirror.py)); Select all of a kind groups by asset
  ([select_kind.js](../../tools/viewer/web/select_kind.js)); Drop to surface lands it by its drawn mesh and refuses a
  box ([align.js](../../tools/viewer/web/align.js), [drop_mesh.js](../../tools/viewer/web/drop_mesh.js)); its flags
  are its asset's roles ([flags_panel.js](../../tools/viewer/web/flags_panel.js)); floors list it by its own box
  ([floor_listings.js](../../tools/viewer/web/floor_listings.js)); the ground reads take its collision solids
  ([cover_wiring.js](../../tools/viewer/web/cover_wiring.js)). Move, turn, copy, paste, carry, delete, undo and group
  are a piece's.
- **A model's `from` is a hint only**: no donor of a prefab's ([builder_session.js](../../tools/viewer/web/builder_session.js),
  [prefabs.py](../../tools/viewer/prefabs.py) `recover_sources`, [prefab_bounds.py](../../tools/viewer/prefab_bounds.py));
  `POST /prefabs/size` boxes it by its asset as the store has it now (`asset_page.LiveAssets`).
- Test hooks `modelMeshReady(id)`, `modelsReady()`, `modelOf(id)`, `modelsTab` ([test_api.js](../../tools/viewer/web/test_api.js),
  [viewer_api_names.json](../../tools/viewer/tests/viewer_api_names.json)). [ARCHITECTURE.md](../../ARCHITECTURE.md):
  the page's model row, the server's reads and the rendering-resources owner. [research/editor-contracts.md](../../research/editor-contracts.md)
  section 27: the page's side.

Checked: `run_tests.py node` (82 files; [made_models_test.mjs](../../tools/viewer/tests/made_models_test.mjs) new: the
scale and keys, Size and Mirror in the numbers, the words, the Models tab's filter, the changed line),
`viewer -k asset_page` (with a prefab's model box through `LiveAssets`), `-k made_mirror`, `-k server_guard`,
`-k test_prefabs`, `repo`; the browser check [browser_models.py](../../tools/viewer/tests/browser_models.py)
(`browser_smoke.py --only models`, a run of its own in `--all`, whose servers now name a scratch assets folder) on a
test server with a generated model: placed twice from the Models tab on the Bar, one mesh between them, sized,
mirrored, undone and redone, moved, Select all of a kind, saved and opened again with every pose and number kept, a
missing asset opened as its box, refused by Drop and saved with its reference; placed and sized in the builder,
saved, opened again, and the prefab placed on the Bar. Looked at headless at 1280, 1024 and 800 pixels wide against
design 3A.

Known gaps: the Assets side, the asset view, the weight lines on the Models rows and the Build windows' weight boxes
are the next stage's; the prefab list's own size of a saved prefab leaves a model's box unknown (its store knows no
assets folder); baked light per part is a later stage (a model is lit live).

Agent use: `viewer.modelMeshReady(id)` tells an agent's page script (the map maker's `surface_drop.py`) a placed
model is drawn in its mesh; `viewer.modelOf(id)` gives its numbers and whether it is its box. A user finds the Models
tab beside Prefabs in the Add panel. No `mapmaker` command changes.
