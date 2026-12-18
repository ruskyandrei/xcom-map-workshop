### A build pins the revisions of the user's assets it uses, and says when they changed

A build now captures the user's assets its project or prefab names once, beside its snapshot, and every later stage
reads that capture alone (the asset library plan, 4.4).

- **The capture** ([asset_pins.py](../../tools/viewer/asset_pins.py) `capture`, `Pins`): every model a document's
  added pieces or a prefab's pieces name, read whole under one hold of the store's lock
  ([asset_store.py](../../tools/viewer/asset_store.py) `capture`), written to `<attempt>/assets` (`pins.json` and each
  asset's record and files), each file's SHA-256 checked again whenever the capture is read. An asset the store lacks,
  of a newer editor, unreadable or damaged is a row with its reason; a store busy with another program's write is
  waited for three times, then the build fails saying so: nothing is ever mixed across revisions.
- **Where it is taken.** The server's builds capture at start ([builds.py](../../tools/viewer/builds.py)
  `capture_assets`), the queue at each attempt's dispatch, a Resume's too ([buildqueue.py](../../tools/viewer/buildqueue.py)),
  from the `assets` folder its context pins ([viewer.py](../../tools/viewer/viewer.py) `queue_context`); prefab tests
  pass the server's assets folder and the build captures it in its work folder. [build.py](../../tools/editor/build.py)
  takes `--assets` (an assets folder, default the settings'; or a capture, taken as it is), captures after the checks
  that write nothing, hands the same capture to the compile and to the copy tool in quick and baked builds, echoes the
  revisions it took and the placed models, says a quick build's even light on a model (KB-41) in the log, and writes the
  manifest's `assets` table (by kind and id: state, revision, content digest, files, the tools' versions, its digest)
  and `models` rows. The proof's `XCOM_MODELS` setting is gone.
- **Staleness.** `asset_pins.build_changes(manifest, root)` is the one judgement of a build against the store: each
  asset whose content or state differs now (an edit, a delete, a restore, a newer editor's save), with words that name
  it; a rename changes no content. Tactical Preview's source check ([tactical_source.py](../../tools/viewer/tactical_source.py))
  calls a build made of other assets stale; the baked light's record ([build_light.py](../../tools/viewer/build_light.py))
  and the project's package summary (`assetsChanged`, which Play's and the install panel's identity read) name the
  changed assets; Play's result carries them; an install warns, installing the build as it was built
  ([installs.py](../../tools/viewer/installs.py)). The queue's job and attempt rows carry the capture's table digest
  (`assets`), the manifest's `assets.digest`.

Checked: `run_tests.py viewer -k test_asset_pins -k test_builds -k test_buildqueue -k test_play -k test_installs
-k test_tactical -k test_build_light`, `editor -k test_build -k test_compiler_model`.

Known gaps: a map pack's export reads the package as before and says nothing of changed assets; the page shows none
of these words yet (the next stage's panels). A queue saved by an older editor has a context without `assets`, so its
first dispatch after the upgrade stops it as one whose settings changed (clear and queue again). The map maker's own
proof of a build is the next stage's; `build_changes` is the call it makes.

Agent use: `build.py --assets` and the manifest's `assets` and `models` tables; `asset_pins.build_changes` tells an
agent whether a build still matches the store.
