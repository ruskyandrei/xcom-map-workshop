### The game's materials by name: an index in the cache, its scan, Cache everything's part and the server's reads

Stage M1 of the asset library plan, items 1, 3 and 4: an index of every material the donor maps hold, so a later
stage can put any game material on a made wall, floor or ground shape by its path, with no donor map to choose.
Nothing here puts a material on a piece yet.

- [material_index.py](../../tools/viewer/material_index.py): the files under `<cache>/materials/` (a record a donor
  map, `index.json`, `scan.json`, textures made on request), `scan` (one at a time under a file lock, the donor maps
  read by spawned workers, progress, a stop file checked between packages, a finished index published by an atomic
  replace and only then; cancelled or failed, the last good index is left and the next scan goes on from the maps it
  finished), `stale` (maps changed, missing or gone; the shader cache or a texture cache changed), `resolve` (a few
  paths now on a cold cache: the maps that hold them found from their tables alone and read whole, their records
  kept for the scan), `search`, `texture_file` and `MaterialIndexRunner`, the server's side (the library runner's
  `material_index`). `MATERIAL_INDEX_VERSION` (1) is the format's own.
- [material_scan.py](../../tools/viewer/material_scan.py): a donor map's record from its bytes alone (each material's
  record on `material_facts.py`, the closure of a copy with its byte estimate, its uses by mesh, slot and kind with
  their world repeat, extent, area and paint, its destroyed twin; its textures; what it only imports), and `locate`
  (a map's materials from its tables alone, a tenth of a second for a large map).
- [material_rows.py](../../tools/viewer/material_rows.py): pure merge rules: holders (game maps first; an imported
  map's record never takes a game path's place), variants, shaders and support for a plain and a fracturing piece
  (`unknown` kept apart from `incompatible`; the support table's game runs in `RUNS`, counted only on the install kind
  they were played on), repeat and tiling, paint, tags from the looks catalogues.
- [viewer.py](../../tools/viewer/viewer.py): `handle_materials` (`GET /materials.json`, `/materials/index.json`,
  `/materials/scan.json`, `/materials/textures/<digest>.dds`, `/materials/swatches/<digest>.png`; `POST
  /materials/scan`, `/materials/cancel`, `/materials/search.json`, `/materials/entries.json`,
  `/materials/records.json`, which answers in `POST /library/materials.json`'s shapes, one answer a source map; that
  route is unchanged), in `Handler.ROUTES` after `library`; `viewer.py materials scan|status|search`; `library
  precache` makes the index after the pieces with the same stop file, and [precache.py](../../tools/viewer/precache.py)'s
  plan and result say its part.
- [research/editor-contracts.md](../../research/editor-contracts.md) section 24 (the files, the record and entry
  shapes, the routes); [ARCHITECTURE.md](../../ARCHITECTURE.md) a row in section 2 and a rule in section 3.

Checked by [test_material_index.py](../../tools/viewer/tests/test_material_index.py) on scratch installs of made-up
maps ([viewer_fixtures.py](../../tools/viewer/tests/viewer_fixtures.py) `material_map`, `material_schema`): cold, warm,
cancelled (on a cold cache and after a change) and changed-install scans, a holder gone, a texture cache changed under
an unchanged map (new digests for its textures only, no map read), an unreadable map, another format version, a busy
cache, an imported map's material beside a game one of the same path, a cold resolve that opens only the holders,
search, textures made once, the command line, Cache everything's part, the runner's job and cancel, every route, the
format's fingerprint (`material_fingerprints.json`) and `RUNS` against the support table; one test resolves a material
of the configured install and skips without one. `test_server_guard.py`'s dispatch order has the new area. A scan of
the whole installed game (Long War Rebalance, read-only, into a scratch cache) took 34 s cold with ten workers and 5 s
warm; its counts match the L0 audits (5,025 game materials, 782 roots, 4,256 instances).

Known gaps: a cold resolve of a widely held material reads every holder whole (about 23 s for two paths held by 17
maps); the records of a donor's earlier files are kept (another install read into the same cache keeps its own).

For agents: `python -B tools/viewer/viewer.py materials status` says whether the index is made and what is stale;
`materials scan` makes it into a cache (`--cache`), `materials search <words>` lists entries; the server's routes are
listed above, and `mapmaker looks material` (next change) reads them.
