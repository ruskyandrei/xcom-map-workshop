### The user's asset library on disk: models, materials and saved looks, saved whole

A new store, [asset_store.py](../../tools/viewer/asset_store.py) (`AssetStore`), keeps the user's own assets in the
folder the `assets` setting names (the asset library plan, 3, 4.2 and 4.3): `models/<id>/asset.json` with the
imported `model.glb`, `materials/<id>/material.json` with its pictures, `looks/<id>.json`, and `.workshop/` for what
stays on this computer. It is built in full for models; materials and saved looks have their schema 1, listing,
saving and reading, so later stages add only what they do.

- **A record** keeps the id (local to its kind, the folder's name, made from the asset's name at import), revision,
  name, tags, when it was made and saved, its origin (the imported file's name as text, never a path), licence and
  credits, and each file's role, bytes and SHA-256. A model adds its size (1), pivot, slots (one for each material its
  triangles take), collision (`hulls`, what the Build makes now), light density (0.2) and optional flags.
  `validate(kind, record, id)` checks every field; a file's name is its role or slot and kind, never the user's.
- **Import** (`import_model`) reads the file through the one checked reader first, decodes its pictures once, then
  copies it in: nothing refers to the original afterwards. A file the reader refuses leaves nothing in the library.
  `preview=True` says what would be written and writes nothing.
- **A save** (`save`) writes the whole revision into a staging folder, reads every file back against its hash, checks
  the revision it was based on (`expected`, 409 with the revision when another was saved since) and a tool's
  conditions (`require`: revision, drafts; shared with the project and prefab stores through `projects.unmet`) under
  the store's lock, and swaps the folder in at once, the one before kept whole in `.workshop/previous`. The swap is
  journaled by [publication.py](../../tools/viewer/publication.py)'s new `swap_folder` and `recover_folder` (the one
  module that moves folders), and the store's lock is its `FileLock`, held against other programs: a save cut short
  at any step is settled before the next listing or write, the asset whole at one revision or the other.
- **Delete** moves the asset and its previous revision to `.workshop/deleted`; `deleted` lists them and `restore`
  puts one back while its id is free. `capture` reads a revision whole under the lock, every file checked, with its
  content digest (`content_digest`: the canonical record without its bookkeeping, and each file's SHA-256), for the
  Build's pinned revisions in the next stage.
- **Other editors' assets**: a record of a schema this editor reads is read as it is and never rewritten on open; one
  of a newer schema is listed `newer` and refused for any change; one that can't be read is listed with why.

- Checked with [test_asset_store.py](../../tools/viewer/tests/test_asset_store.py) (21 tests: a fresh library's
  import, the source removed, malformed and over-limit files leaving nothing, hostile names, a conflicting save, the
  previous revision kept, a save stopped after each of the swap's five steps and settled by another store, a journal
  that can't be read, the lock held by another program, delete and restore, schema 1 read untouched from the kept
  fixture [asset_fixtures/schema-1](../../tools/viewer/tests/asset_fixtures/schema-1), a newer schema left alone,
  materials and looks), and the atomic files test (no module but publication.py moves a folder).
- Known gaps: no server routes and no page yet (L2a); a page's drafts of an asset are not kept yet, so `require`'s
  `drafts` finds none; the list of references a delete affects comes with the server's routes.
- Agent use: `mapmaker asset` (the next commit) reads and writes a workspace's store through this module.
