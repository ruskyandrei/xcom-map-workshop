### Every read of the asset library settles an interrupted save first

**KB-177.** A save stopped with the model's folder set aside, then read by a fresh store before anything listed the
library, made a Build's capture take the model as missing; and a bundle's import stopped with one asset in place was
read half written. Only a listing settled the journals; `load` and `capture` read the folders as they were.
[`AssetStore.locked`](../../tools/viewer/asset_store.py) now settles every journal (`_settle`: a single save's by
`publication.recover_folder`, a bundle's whole by `recover_many`) as the first thing each hold of the lock does, so a
record read, a capture for a Build ([asset_pins.py](../../tools/viewer/asset_pins.py), under one hold) and an
agent's read never see an asset set aside or a bundle half put in. `recover()` still removes the staging folders no
journal names and says what was settled since it last ran, by itself or by a read before it, once.
[asset_offers.py](../../tools/viewer/asset_offers.py) `library` gives what each of its three listings settled (it gave
only the last's, which was empty). [editor-contracts.md](../../research/editor-contracts.md) section 24 says when
recovery runs.

Checked with [test_asset_pins.py](../../tools/viewer/tests/test_asset_pins.py)'s two new cases, which failed before
the change as the review saw: a capture after a save stopped at `old-aside` takes the model whole at revision 1 (it
took it as missing), one stopped at `new-in-place` at revision 2 with its journal settled (the journal stayed); and two
models replaced together, stopped after the first was in place, are read by a fresh store at revision 1 each with their
first content, the settle said once by the next `recover()`. The viewer suite's store, pins, exchange, look bundle,
break, pair, writes, page and material tests pass.

Agent use: `GET /assets/library.json` (`mapmaker asset list --editor`) reports in `recovered` what its listings
settled, as `their-recovered` notes; nothing an agent types changed.
