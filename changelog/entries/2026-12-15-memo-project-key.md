### Compare the current project once per synchronous refresh

[Document state](../../tools/viewer/web/document_state.js) memoizes the current key in
[the edit event](../../tools/viewer/web/app.js). [Dirty checks](../../tools/viewer/web/document_session.js)
compare it to the current baseline. [Piece status](../../tools/viewer/web/piece_status.js) delays
summaries during a drag and reuses the status text. Explicit saves and recovery keep their own states.

The [probe](../../tools/viewer/perf_probe.py) with `--picks` and its [observer](../../tools/viewer/tests/perf_watch.js)
counted four serializations per ordinary pick before, one after, across eight picks with 535 Bar
additions. Undo returned to the saved state. Installed inspection reads the same saved document.
This affects interactive status work only.
