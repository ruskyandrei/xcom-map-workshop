### A breaking model is passed on with its wreck, judged beside it

A model that breaks and leaves another as its wreck now goes into a bundle with that wreck, and an import judges the two
side by side:

- **Export** ([asset_bundles.py](../../tools/viewer/asset_bundles.py) `of_model`, `of_prefab`): the wreck of each
  breaking model is carried once, before the model; one the library can't give is named in the manifest's `missing`
  (`wreckOf`), and the model goes all the same (it breaks leaving nothing where it lands, until the wreck is there).
  The bundle format is unchanged.
- **Import** ([asset_exchange.py](../../tools/viewer/asset_exchange.py) `plan`, `resolve`): the wreck is a row of its
  own, judged as any model (added, the same, reused or in conflict). The model is judged by its own content with its
  wreck reference read as the wreck's content ([asset_breaks.py](../../tools/viewer/asset_breaks.py)
  `judged_digest`), so it is the same as a model here only where its wreck is the same content too, whatever id and
  revision each library gives it. Written, its reference points where the wreck ends up: the same id, the one reused,
  or the new id a kept-both conflict gives it. A wreck the bundle names without carrying is a `missing` row: one this
  library holds of that id is taken at its revision, else the model leaves nothing until it is imported. The store's
  rules on the reference hold through `commit_many` (a wreck that breaks is refused whole).

Checked with the viewer suite's `test_asset_breaks` (`Bundles`, across two libraries: added together and the same
again, a wreck kept as a new id taking the reference with it and reused after, the same model with another wreck in
conflict, a wreck left out named) and its `exchange` and `bundle` tests.

Agent use: `mapmaker asset export` and `asset import` (the bundle routes) carry and judge it as above; the plan's
rows say `wreck`, the missing rows `wreckOf`.
