### Reuse checked paint pictures when reopening an editor project

The [preview renderer](../../tools/viewer/baked_preview.py) now gives the [viewer](../../tools/viewer/viewer.py)
a small manifest and serves each PNG by its SHA-256 digest. The server uses up to 640 MiB
of temporary files. The [browser store](../../tools/viewer/web/storage.js) keeps up to
256 pictures and rechecks them before use. [Paint materials](../../tools/viewer/web/paint_materials.js)
share [texture loads](../../tools/viewer/web/scene_pieces.js) and retain the prior material
while a replacement loads. A missing picture gets one retry.

[EXP-231](../../research/experiments/EXP-231-painted-preview-delivery.md) matched all 285 pictures
and slots on a scratch copy. Repeat paint traffic fell from 136.48 to 0.13 MB and first
draw from 55.83 to 46.60 s in the samples. The initial open took 3.2 s longer. Corrupting
one browser entry fetched just that picture. The [opening probe](../../tools/viewer/tests/perf_project.js)
reports paint traffic and [distinct mesh request bodies](../../tools/viewer/tests/perf_watch.js).

Checks included 44 viewer tests, five Node files, web names and the repository suite.
The [server](../../tools/viewer/tests/test_server_guard.py), [page cache](../../tools/viewer/tests/test_baked_preview.py),
[materials](../../tools/viewer/tests/paint_materials_test.mjs) and [storage](../../tools/viewer/tests/storage_test.mjs)
tests cover cache headers, eviction, cancellation, changed inputs and failed replacements.
The installed agent commands and project format are unchanged. Only the editor preview
uses these images. No game check was run.
