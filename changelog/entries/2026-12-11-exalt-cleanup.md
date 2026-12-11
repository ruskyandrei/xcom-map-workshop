### Preview and edit the scenery that disappears on EXALT missions

One variant serves abduction and both EXALT missions. The [EXALT view](../../tools/viewer/web/exalt_cleanup_wiring.js)
switches between game rules and keeping the dressing. It can show removed objects for editing. Pick a piece
or emitter and choose Auto, Keep or Remove for both EXALT missions. The [guide](../../tools/release/guide/guide.html)
describes the controls. [Schema 20](../../research/editor-contracts.md) retains the old behaviour on opening
older projects with an added EXALT mission.

The [compiler](../../tools/editor/stream_edits.py) keeps the donor landing separate. The
[Build](../../tools/bake/exalt_cleanup.py) matches the actual placed actors including copies, tags nearby
alien vapour for the original cleanup actions and verifies changed tags on readback. The
[preview](../../tools/viewer/web/exalt_cleanup.js) uses the same [test cases](../../tools/viewer/tests/exalt_cleanup_cases.json).
[Library templates](../../tools/viewer/library.py) now carry the tags too.

Checked with compiler, storage, native writer and page tests, the [EXALT browser check](../../tools/viewer/tests/browser_exalt.py),
a save and reopen of an older project, and [EXP-140](../../research/experiments/EXP-140-exalt-cleanup.md)
on the LWR v3 lab copy, including a data recovery quicksave and a protected pod in extraction (F-381).
The in-game checks used quick Builds. A full Build read back with the same records, tags and tile data.
The missions share their initial tiles and lighting. The automatic vapour
association uses two known particle systems within two tiles. Other effects can be marked individually.
