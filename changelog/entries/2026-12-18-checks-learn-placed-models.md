### The map maker's checks learn the placed model

The checks an agent runs on a map know a placed model (the asset library plan, 22.5), and the map maker's own
compiles read the workspace's models.

- [project_checks.py](../../tools/mapmaking/project_checks.py) (`mapmaker check project`): a model's box is its
  asset's at its scale, turned about its pivot (`model_box`, from the workspace's assets through
  [model_assets.py](../../tools/mapmaking/model_assets.py)), its collision and roles its asset's with the placement's
  flags over them; the overlap, support and door parts take it (one whose collision is `none` stands in nothing). A
  model whose asset the workspace lacks or can't read is named with its id and why (`model-missing`, a warning: the
  Build leaves it out, the project keeps it), and the parts go on without it.
- [cover_checks.py](../../tools/mapmaking/cover_checks.py) (`mapmaker check cover`): a model is judged as one thing
  over its built cuts' collision (its copy, or each `<actor>_part<k>`), its cover its role; a side of that collision
  ending 32 to 56 units into a tile is warned of as `cover-gap` by the compiler's own rule for a sized copy
  (`compiler.cover_gaps`, F-318).
- [build_checks.py](../../tools/mapmaking/build_checks.py) (`mapmaker check play`): a model whose Floor is on is a deck.
- [surface_drop.py](../../tools/mapmaking/surface_drop.py) (`mapmaker drop`): placed models' meshes are waited for
  through the page's `viewer.modelMeshReady(id)` where the page has it; without it the answer says how many models it
  could not wait for (`models-not-waited`).
- [project_view.py](../../tools/mapmaking/project_view.py) (`mapmaker inspect`) shows a model by its asset's name and
  id, the revision it names, its scale and that it has no hit points (`model` in its entry), its box its asset's;
  [patch_ops.py](../../tools/mapmaking/patch_ops.py)'s diff says an added or changed model by its asset, revision,
  scale and no hit points.
- [map_runs.py](../../tools/mapmaking/map_runs.py) `compile_saved` (`mapmaker compile`) and
  [project_edits.py](../../tools/mapmaking/project_edits.py) `compile_document` (the compile a change list is checked
  by) capture the models a document names from the workspace's assets first (`model_assets.compile_with`), as a Build
  does, so a placed model compiles instead of being left out as `model-missing`.

Checked: [test_placed_models.py](../../tools/mapmaking/tests/test_placed_models.py) `Checks` (box and roles, overlap,
a floating model, a missing asset named with the ids the workspace has, inspect's and the diff's words, the cover
audit over two cuts with the gap warned of and a model with cover off passed over, the drop's hook);
[test_map_runs.py](../../tools/mapmaking/tests/test_map_runs.py)'s compile mock takes the capture; `run_tests.py
mapmaking -k test_placed_models -k test_project_checks -k test_cover -k test_build_checks -k test_surface_drop -k
test_project_edits -k test_map_runs`.

Known gaps: the page's `viewer.modelMeshReady` is not in this branch (the page's part adds it); until then `drop`
measures what had loaded and says so. The diff's words give the asset's id, not its name (the diff reads no store);
`inspect` gives both.

Agent use: `mapmaker check project <key>`, `mapmaker check cover <key>` and `mapmaker inspect <key>` show models as
above; `mapmaker compile <key>` compiles them.
