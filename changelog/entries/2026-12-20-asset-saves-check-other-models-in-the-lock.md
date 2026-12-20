### A model's save checks the other models inside the store's lock

**KB-181.** Two editors could each save one model to break into the other: `AssetStore.save` checked the rules across
assets (a wreck may not break, a model that is another's wreck may not break: `asset_breaks.references`; a slot's
material is held) before taking the write lock, and the revision check inside the lock covered only the model being
saved, so two saves checked at once both landed and each record then failed `wreck_refusal` with `wreck-breaks`.
[`save`](../../tools/viewer/asset_store.py) now makes those checks inside its lock, after the revision check, so the
second save sees the first one's write; [`adopt`](../../tools/viewer/asset_store.py) (a map maker's copy of one of the
user's assets) does the same. `commit_many` made them in its lock already.

Checked with [test_asset_store.py](../../tools/viewer/tests/test_asset_store.py)'s new `Concurrent` case: two stores
on one folder, on two threads, each saving one of two models to break into the other, both held after the check until
the other has checked too where that is possible. Before the change both reached revision 2 (the review's outcome);
now one does and the other is refused `wreck-breaks`, and neither record fails `wreck_refusal` afterwards. The
viewer suite's store, break, pair, writes and material tests pass.

Agent use: none changes: an agent's offer (`POST /assets/models/<id>/offer`) and fetch (`mapmaker asset fetch`) save
through these two, and are refused by the same rule as before, now also when another save comes between.
