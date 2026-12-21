### Copy generated geometry and paint once per editor snapshot

[Document state](../../tools/viewer/web/document_state.js) now passes each added actor's live root to
the [record writer](../../tools/viewer/web/piece_records.js) during the synchronous snapshot. The writer
copies the editable fields once. Clipboard state, saved records and the builder still own their copies.
The saved format and agent project API are unchanged.

[Snapshot coverage](../../tools/viewer/tests/document_snapshot_test.mjs) checks copy counts, linked parts,
paint, size, blasts, break groups, record ordering and mutations on each side. Eight targeted Node files,
the web names check and the repository suite passed. The [project browser check](../../tools/viewer/tests/browser_projects.py)
on a scratch Bar project passed save, reopen, draft recovery, conflict and overwrite.

In a warmed headless scene with 2,719 additions, switching between the old and new copy paths
cut clone calls from 896 to 448. Over 15 samples per path after warm-up, median snapshot time fell
from 249 to 128 ms. Move through the next draw fell from 357 to 238 ms and undo from 358 to 243 ms.
Undo and redo restored exact state keys and dirty flags, and the scratch file stayed unchanged.
Separate cold page loads gave inconsistent timings. These medians apply to that warmed scene.
