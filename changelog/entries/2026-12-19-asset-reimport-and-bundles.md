### Reimport a model, and pass models and prefabs on as bundles

The user's models now have a life after their first import (asset library stage L2b, items 1 to 4).

- **Reimport…** on a model's card (the Open window's Assets side) and in the asset view's Model menu takes a new .glb
  for the model.
  - The Import window shows what it would change before anything is written: size in tiles, where it stands about its
    pivot, triangles, slots kept, renamed (matched by name, then by order), added and gone, collision helpers, and what
    a placement adds.
  - Reimport saves the next revision and keeps the one before. The model's size, pivot, collision mode and cell,
    flags, light and each slot's glow and bound material stay where the slot still exists; a slot that goes is named
    with what it held.
  - A model far larger or standing elsewhere about its pivot is shown, never refused.
  - [`asset_reimport.py`](../../tools/viewer/asset_reimport.py) holds the plan and preview, and `AssetStore.reimport` in
    [`asset_store.py`](../../tools/viewer/asset_store.py) saves it.
- **Export** on a model's card and in the Model menu saves a bundle: one .zip with the model's record, its file and the
  files it was made from, plus a manifest and a README.
  - The manifest is versioned and gives ids, kinds, files, sizes, SHA-256s, the editor's version, licences and
    credits.
  - A prefab's Export on the Prefabs side offers "With its N models" (on by default). Without them, it says what a file
    naming its models by id leaves out.
  - The same content makes the same bytes: [`asset_bundles.py`](../../tools/viewer/asset_bundles.py) `stored_zip` is the
    one writer, and an agent's offer (`asset_transfers.bundle_of`) now uses it too.
- **A bundle imports** through the Assets side's Import… and drop zone, and through the Prefabs side's Import….
  - It is checked whole first: the zip itself, declared names only, sizes capped while read, SHA-256s, each model
    through the one checked reader and the store's validator, and the prefab through its own.
  - The window then lists each asset: new, already in the library, the same content under another id (reused), or in
    conflict with a model or prefab of the same id. A conflict starts on Keep both (the incoming one under a new id,
    the prefab's references remapped). Replace yours says what saved prefabs, projects and the open document it
    changes.
  - Import writes everything together or nothing:
    - `AssetStore.commit_many` stages every model, then puts them in under one journal (`publication.swap_many`).
    - The prefab is saved last by its own store.
    - `recover()` settles an import stopped part way.
  - A plain prefab file's import now names the models the library lacks.
  - [`asset_exchange.py`](../../tools/viewer/asset_exchange.py) holds the routes. On the page:
    [`asset_import.js`](../../tools/viewer/web/asset_import.js), [`asset_library.js`](../../tools/viewer/web/asset_library.js),
    [`prefab_browser.js`](../../tools/viewer/web/prefab_browser.js), with their words in
    [`asset_exchange_words.js`](../../tools/viewer/web/asset_exchange_words.js).
- **The upload's progress and Cancel** serve a bundle as they serve a model (`?bundle=import`, up to 1 GiB).
- The routes, the bundle's format and the conflict rules are in
  [research/editor-contracts.md section 27e](../../research/editor-contracts.md).

**Checked:**

- [`test_asset_exchange.py`](../../tools/viewer/tests/test_asset_exchange.py) covers:
  - reimport: a changed file keeping every override, a renamed and a removed slot, a refused file and a stale revision
    leaving the model as it was, and a reimport cut short at each step settled whole;
  - export: the same bytes twice, with nothing of the computer in them;
  - import:
    - a clean second library takes a prefab with its model, built to the same mesh bytes;
    - a conflict is kept both ways, and a replace works;
    - the same content is reused;
    - a path outside the bundle, an oversized file, a truncated zip and mismatched digests are each refused whole, with
      a reason and a remedy;
    - an import failing between assets, or stopped there, leaves the library exactly as it was.
- [`test_asset_exchange_routes.py`](../../tools/viewer/tests/test_asset_exchange_routes.py) runs the routes on a real
  server.
- [`asset_exchange_words_test.mjs`](../../tools/viewer/tests/asset_exchange_words_test.mjs) checks the window's words.
- The `viewer` tests on assets, prefabs and atomic files, the map maker's offer and transfer tests, and the `repo`
  suite pass.

**How a user and an agent find it:**

- A user finds Reimport… and Export under a model's card and in the Model menu, and Import… takes a .zip.
- An agent finds the routes in contracts section 27e; its `mapmaker` commands come with the map maker's part of this
  stage.

**Known gaps:**

- The browser check, the Tiles view and the bug report's summary come in later commits of this stage.
