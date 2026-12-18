### The server writes the user's assets: a bounded upload, its check, the import, edits, delete and restore

The editor's server now takes the writes the asset library's windows need, under `/assets/` beside the reads
([asset_writes.py](../../tools/viewer/asset_writes.py), routed by `handle_assets` in
[viewer.py](../../tools/viewer/viewer.py), its POST, PUT and DELETE areas in `Handler.ROUTES`):

- **A file sent to be imported** is streamed into the store's `.workshop/uploads` under a token the server makes (the
  file's name is kept as words only, never a path), bounded by the import's own 256 MiB (refused before a byte is
  kept), by four waiting at once and by the disk's room, and one cut short keeps nothing. Its check says what the
  reader found (size in tiles and storeys, triangles, each slot's pictures and their sides, collision, light, notes,
  the limits table) or why it refuses the file, with the reader's code, place and remedy; a refused file is let go at
  once. Nothing reaches the library until Import, and Cancel lets the upload go.
- **A model's edits** save at the revision they were made on (409 with the revision saved since), with only the fields
  the editor edits sent over the saved record, so a field another tool adds is kept. Save as new and Duplicate make a
  new model of the same file; a rename keeps the id.
- **Favourites** are this computer's, in `.workshop/favourites.json` ([asset_store.py](../../tools/viewer/asset_store.py)
  `favourites`, `star`); **delete** moves a model to the deleted assets, listed by `GET /assets/deleted.json`, and
  **restore** puts it back (refused while another model has its id).
- The page record gains what the asset view edits and shows ([asset_page.py](../../tools/viewer/asset_page.py)): size,
  pivot, origin, each slot's textures with the file's pictures they are made from, the collision modes the Build makes
  (read from its own answer, so a later mode appears when the Build makes it), a mode's solids before it is saved, and
  a model of a newer editor's schema read to be shown, never saved.
- Each write is an `asset` line in the editor log naming the model ([editor_log.py](../../tools/viewer/editor_log.py)),
  an upload's check a `job` line.

The routes' shapes and bounds are [research/editor-contracts.md](../../research/editor-contracts.md) sections 27 and
27a, and the log's section 18.

Checked: `run_tests.py viewer -k test_asset_writes -k test_asset_page -k test_server_guard -k test_asset_store`
([test_asset_writes.py](../../tools/viewer/tests/test_asset_writes.py): an import kept only once saved, a refused file
leaving nothing, the bounds, Cancel, a conflict, Save as new, Duplicate, favourites, delete and restore, a page
elsewhere refused; the dispatch order test brought up to date).

Known gaps: the page's windows that use these come in the next commits of this stage.

Agent use: an agent can drive the same routes from the editor's own page (the browser check does); the map maker's
`asset ... --editor` commands that will call them are a later stage's.
