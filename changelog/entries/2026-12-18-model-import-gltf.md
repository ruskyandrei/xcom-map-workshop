### A .gltf with its files comes in as a model, made into one .glb and kept under source/

The asset library's stage L1c, item 7 (decision D12). An import may now be given a `.gltf` and its buffers and
pictures:

- [model_bundle.py](../../tools/bake/model_bundle.py) reads only the files given (a folder's, links and junctions
  refused, or the `.gltf` and its files one by one, none outside its folder) and resolves each buffer's and picture's
  address against them: a `data:` address in base64 is decoded in place; a URL, a `file:` or drive address, an
  absolute, parent or device path and a stream are refused, as are names that differ only in case and a file it names
  that is not given. The file count (63), the bytes read (256 MiB) and the pictures' decoded pixels (64 Mi, from their
  headers) are held before anything is decoded, each refusal with both numbers. The buffers and pictures are joined
  into one self-contained `.glb`, which the one checked reader reads and the Build, the cache and the page take as the
  asset's `model.glb`; files it names nowhere are left out and noted.
- The store ([asset_store.py](../../tools/viewer/asset_store.py) `import_gltf`) keeps the originals under the asset's
  `source/` (`scene.gltf`, `buffer-<k>.bin`, `picture-<k>.<png|jpg>`, role `source`) with the names given as text
  (`origin.sources`); a build's capture copies them with the rest ([asset_pins.py](../../tools/viewer/asset_pins.py)).
  Contracts section 24.

**For agents.** `mapmaker asset import <model.gltf>` (or its folder, or the `.gltf` and its files) imports it,
`--preview` writing nothing; its notes name each kept source and any file left out
([asset_commands.py](../../tools/mapmaking/asset_commands.py)); the skill's
[models page](../../tools/mapmaking/skill/references/models.md) says so.

**Checked** by [test_model_bundle.py](../../tools/bake/tests/test_model_bundle.py) (the made `.glb` reads as the
original, written-in addresses and spaces in names, unused files, every refused address, case aliases and plain
names, the three limits at the limit and one over with nothing read past them, a folder's link or junction, a file
outside the `.gltf`'s folder, the store's `source/` files and a capture of them) and
[test_asset_commands.py](../../tools/mapmaking/tests/test_asset_commands.py) (by itself, its folder and its files, a
missing file refused with nothing written), with `.gltf` files written in code
([shared_fixtures.py](../../tools/tests/shared_fixtures.py) `to_gltf`).

**Gaps.** The editor's page has no picker for a `.gltf` and its files yet (the page's stage); an archive (`.zip`) is
not read.
