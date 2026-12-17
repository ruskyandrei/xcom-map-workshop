### Check New map and Independent map in the editor

Added [a browser check](../../tools/viewer/tests/browser_new_map.py) on Bar to the
[smoke schedule](../../tools/viewer/tests/browser_smoke.py). On a disposable project server
use `--projects --only new-map`. The scheduled run uses its own temporary project stores.

The check edits the game identity of an existing layout, tests Reset all and Undo, saves and
reopens it, then checks Back and cancellation with unsaved work. It creates a 45 × 54 × 12
starter, verifies the locked identity and mission after a reset, undoes the reset, saves a
separate copy, reopens it and compares all three projects with the server.

Passed on a local LWR source with no browser or server errors. Checked the smoke schedule and
repository suite. No game was launched. This adds test coverage only. The installed editor,
agent commands and their discovery are unchanged.
