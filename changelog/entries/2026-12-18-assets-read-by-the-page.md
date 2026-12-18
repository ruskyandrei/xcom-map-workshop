### The server gives the page the user's models: a listing, a record and their files by digest

- [asset_page.py](../../tools/viewer/asset_page.py): the listing of the user's models with each one's size in tiles
  and storeys and its triangles (`listing`), one model's page record (`model`): its mesh at scale one written by
  [mesh.py](../../tools/viewer/mesh.py)'s writer from `asset_model.geometry` (the Build's triangles and corner frames,
  in the page's axes), each slot's textures as DDS files around the exact mip blocks the Build writes
  (`material_make.encoded`), each slot's material the Build's instance of the control with its program sliced again at
  `EmsValue` 1 (or a plain one, labelled, where the control can't be read), the collision solids for the cover
  preview; a missing model's 404 says what the deleted assets keep of it (its box). `page_arrays` is the triangles at a
  signed scale, the twin of the page's [made_models.js](../../tools/viewer/web/made_models.js) `scaledArrays`, both held
  to [model_scale_cases.json](../../tools/viewer/tests/model_scale_cases.json).
- [viewer.py](../../tools/viewer/viewer.py): `handle_assets` in `Handler.ROUTES` (GET `/assets/models.json`,
  `/assets/models/<id>.json`; nothing else, no writes) and `/cache-assets/` in `translate_path`, which serves only a
  digest's page mesh and a texture key's page DDS from the cache (`asset_page.file_path`), never the assets folder. The
  store is the settings' `assets` folder, as the Build reads it; the editor log already writes that folder as
  `<assets>`.
- [research/editor-contracts.md](../../research/editor-contracts.md) section 27: the routes, the record and the files.

Checked: `run_tests.py viewer -k asset_page` (the listing, the record, the files' bytes against the Build's cached
mips, the control's record and program on a slot, a missing and a deleted model, the routes on a real server, what
`/cache-assets/` refuses), `-k server_guard` (the dispatch order with `assets`), `node shared_cases_test.mjs` (the
scale cases on the page's twin). Tried by hand on a scratch cache with the game's control material: the program
sliced again gives the scalar pack `[1, 0, 0, 0]` where the control's own has 3.

Agent use: an agent reads `GET /assets/models.json` and `GET /assets/models/<id>.json` on its editor to see what the
page will draw (a model's facts, its slots' materials, whether it is drawn in the game's shader or an approximation);
`mapmaker asset list` and `show` stay the workspace's way. No `mapmaker` command changes: the routes are the page's.
