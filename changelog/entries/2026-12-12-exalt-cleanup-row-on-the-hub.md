### The EXALT cleanup's piece panel row registered with the edit hub, unchanged

ARCHITECTURE.md's rule for the page says an area's part of the piece panel is registered with one of the edit hub's
select runs, never called by name from `select`; the EXALT cleanup's In EXALT missions row was called by name
(`cleanup.inspector(root)` in [selection.js](../../tools/viewer/web/selection.js)). And a factory's functions are
destructured in app.js under their own names; the cleanup's were passed round as one object (`cleanup`).

- [exalt_cleanup_wiring.js](../../tools/viewer/web/exalt_cleanup_wiring.js) registers its row with the
  `select-sections` run (`onHub('select-sections', 'cleanup', ...)`), first in the run as the call stood before the
  other sections ([edit_hub.js](../../tools/viewer/web/edit_hub.js) `RUNS`), and returns `cleanupFlyout` and
  `cleanupHidden` (its `flyout` and `hidden`, renamed), which [app.js](../../tools/viewer/web/app.js) destructures and
  gives to the EXALT view ([exalt_wiring.js](../../tools/viewer/web/exalt_wiring.js)), the Effects view
  ([effects_wiring.js](../../tools/viewer/web/effects_wiring.js)) and the cutaway
  ([cutaway.js](../../tools/viewer/web/cutaway.js)); the selection is no longer given it. app.js's comment above the
  factory says what it is and why it is made there, and [ARCHITECTURE.md](../../ARCHITECTURE.md)'s row names it all.

Checked: `tools/repo/moved_code.py` on the six page files (every function the same but `select`, which loses the one
call, the factories' parameter lists and the two renamed, whose bodies are the same), `web_names.py` (no finding in
the files changed; its seven are older), the node suite (73 files, the hub's test among them), and the browser checks
`api-names`, `exalt` (the cleanup's flyout, preview and the In EXALT missions row of a piece and an effect) and
`projects` on a test server, no page or server error.
