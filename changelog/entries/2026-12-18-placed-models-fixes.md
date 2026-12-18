### Placed models: a prefab's models read before they are made, no pose rule, and the prefab checks' schema

- [prefab_place.js](../../tools/viewer/web/prefab_place.js): a prefab's or a carried copy's placed models are read
  before their templates are made, so each one is named and flagged as its asset is from the first placing; a model
  whose asset is missing is said in the banner as placed as its box (it was counted among the pieces left out), and a
  saved selection's model names no donor map.
- [scene_pieces.js](../../tools/viewer/web/scene_pieces.js) `recipeOf`: a placed model takes no pose rule of its
  donor's (the grid chip, Align to game pose and the builder's grid alignment leave it where it stands).
- [models_tab.js](../../tools/viewer/web/models_tab.js): a model's picture under way holds Cache everything's release
  ([precache_pictures.js](../../tools/viewer/web/precache_pictures.js) `busy`, through [app.js](../../tools/viewer/web/app.js)).
- [asset_page.py](../../tools/viewer/asset_page.py) writes its page files through `atomic_files.write_bytes` (KB-10's
  rule, held by `test_atomic_files.py`).
- The browser checks that save a prefab ([browser_editing.py](../../tools/viewer/tests/browser_editing.py) made-prefab,
  [browser_ladders.py](../../tools/viewer/tests/browser_ladders.py), [browser_library.py](../../tools/viewer/tests/browser_library.py))
  read the prefab schema 11 that a placed model brought (stage L1b left them at 10).
- [made_models_test.mjs](../../tools/viewer/tests/made_models_test.mjs): a missing model's row in the Build window's
  left-out list, as the compiler's `model_edits.refuse` gives it.

Checked: `run_tests.py node`, `viewer` (whole), `repo`; `browser_smoke.py --all --runs durability,builder,models,
editing,size` on fresh test servers with a scratch cache and scratch assets folders.

Agent use: none changes; the test hooks are those of the change before.
