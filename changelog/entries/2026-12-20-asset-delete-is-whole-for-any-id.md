### Deleting an asset finishes whole or not at all, for any id

**KB-182.** `AssetStore.delete` moved the asset into its deleted entry, then its previous revision beside it as
`previous`; nothing put the first move back when the second failed, so the editor answered 500 while the asset had left
the live list. For an asset whose id is `previous` (or a look's `previous.json`) both moves had the same destination, so
deleting one with a previous revision always failed that way.

[asset_store.py](../../tools/viewer/asset_store.py):

- A deleted entry keeps the previous revision as `.previous` (`DELETED_PREVIOUS`; a look's `.previous.json`), a name no
  asset id can take, so every id is safe and none is refused. `restore` reads it, and still reads the `previous` of an
  entry an earlier editor wrote (except where that is the asset's own name).
- A move refused part way puts back what had moved, removes the entry and answers 500 `delete` saying the asset is as
  it was (or, if even that is refused, where the asset is kept).

The ids that meet another of the store's own names were looked for: journals (`<kind>-<id>.json`, `many-<token>`),
staging tokens, the previous revisions and their `.aside` copies (an id holds no dot) and the deleted entries
(`<time> <id>`) take none; this was the one. [editor-contracts.md](../../research/editor-contracts.md) section 24 gives
the entry's layout and the delete's rule.

Checked with [test_asset_store.py](../../tools/viewer/tests/test_asset_store.py)'s `Deleting` cases: a model and a
saved look of id `previous` with two revisions are deleted and restored whole, their previous revisions with them
(before the change, the review's 500); a delete whose second move is refused leaves the library byte for byte as it was
and lists nothing as deleted (before, the asset had gone with no code); and an entry of the earlier layout is restored
with its previous revision.

Agent use: `mapmaker asset delete <id>` deletes in the workspace's store through the same code, and the editor's
`DELETE /assets/models/<id>.json` answers 500 `delete` with the asset left as it was; nothing an agent types changed.
