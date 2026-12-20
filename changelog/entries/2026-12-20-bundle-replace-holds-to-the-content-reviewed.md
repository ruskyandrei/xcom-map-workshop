### A bundle's Replace holds to the content that was reviewed

**KB-178.** With the Import window open on a conflict, deleting the library's asset and making another under its id
left it at the same revision, and Replace then wrote over the new asset without another review: the import compared
each row's state and revision only. Now:

- The import's `seen` holds each row's state, the revision **and content digest** of the asset of its id here, and the
  asset it reuses ([asset_exchange.py](../../tools/viewer/asset_exchange.py) `seen_of`, `SEEN`); a prefab's row gives
  its content digest too (`here.digest`, `asset_store.prefab_digest`). A library that differs from what was reviewed is
  a 409 `changed` with the plan as it stands, which the window shows again.
- A replace's write carries the digest it was reviewed over, and
  [`AssetStore.commit_many`](../../tools/viewer/asset_store.py) checks it with the revision inside its lock (a look's
  and a prefab's too), so a change between the import's own plan and its write is a 409 `changed` as well
  (`import_bundle` plans again and answers with the new plan).
- The Import window sends the new fields ([asset_import.js](../../tools/viewer/web/asset_import.js) `seenOf`), and
  `mapmaker asset import <bundle.zip>` sends `seen_of`'s
  ([asset_bundle_commands.py](../../tools/mapmaking/asset_bundle_commands.py)).

[editor-contracts.md](../../research/editor-contracts.md) section 27e gives the new `seen`.

Checked with [test_bundle_dependencies.py](../../tools/viewer/tests/test_bundle_dependencies.py): a reviewed crate
deleted and made again at revision 1 before the write is refused as `changed` and stays as it is, then goes ahead once
reviewed again (this failed before the change: the replace went through); and the same between `import_bundle`'s own
plan and its write (failed without the store's digest check). The viewer suite's exchange, break, look bundle and
two-library tests send `seen_of`'s `seen` and pass, and the browser run `assets` imports a bundle through the window.

Agent use: `mapmaker asset import <bundle.zip>` holds its write to the plan it made the same way; nothing an agent
types changed.
