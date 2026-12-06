### "Open … in the builder" no longer stays after its prefab is deselected

A placed prefab picked offers "Open <name> in the builder" in the piece panel's group section. Picking two or more
loose pieces after it showed "Not grouped" with that button still there, for the prefab picked before (B23 of the
Discord list). The group section's "Not grouped" path returned before the line that set the row, so the row kept
what the last group left; it is now hidden with the other group-only rows, before that return
([groups.js](../../tools/viewer/web/groups.js) `groupPanel`).

Checked: the browser check prefabs ([browser_smoke.py](../../tools/viewer/tests/browser_smoke.py) `prefab_library`)
picks two loose pieces of the Bar after the placed prefab (the section reads Not grouped, Group is offered, the row is
hidden) and the prefab again (the row is back, with its name), on a test server; it fails at that step without the
fix. Not in KNOWN-BUGS.md.
