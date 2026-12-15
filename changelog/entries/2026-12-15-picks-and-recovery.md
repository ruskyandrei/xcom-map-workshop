### Preserve pending recovery during selection

[Document scheduling](../../tools/viewer/web/document_session.js) and [status](../../tools/viewer/web/piece_status.js)
leave unchanged content alone on plain picks. A failed write retries unless superseded.
Late replies check the active document. Ordered writes and drag guards remain in place.

The [probe](../../tools/viewer/perf_probe.py) with `--check-picks` saved Bar, pasted 535 roots and
made eight picks. One recovery PUT completed during picking, previously zero. Three more picks
1.3 seconds apart sent zero further PUTs, previously three. No pick serialized the project.
Undo matched the saved baseline. Viewer project and write-condition tests cover server behaviour.
This affects only interactive recovery scheduling. Installed agent writes retain the same permissions.
