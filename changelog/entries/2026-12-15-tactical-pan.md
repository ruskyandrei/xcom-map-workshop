### Keep Tactical Preview's periodic check out of the document

[Tactical Preview](../../tools/viewer/web/tactical_wiring.js) now checks for unsaved edits when entering the
view and on document notifications. Its periodic update compares the small build and mission fields and asks
for the existing preview job's status. That verifies the saved input once and reuses the grid summary.
[Overlay lines](../../tools/viewer/web/tactical_overlay.js) only pass dash settings to dashed materials,
avoiding repeated console warnings when the markers are drawn.

In a nine-second browser pan with both endpoints pinned on a saved map, the four slowest updates spent
13.7 to 14.5 ms each comparing the document. Repeating the pan after the fix made no such comparisons.
The longest preview update went from 14.7 to 0.3 ms in that check. The timings describe this scene only.

The [browser check](../../tools/viewer/tests/browser_tactical.py) pans during a status check and checks both
endpoints remain pinned. [Preview tests](../../tools/viewer/tests/test_tactical_preview.py) cover stale saved
bytes and a single verification without recounting the grid. Ran the tactical viewer, node and mapmaking
checks and the repository checks. No agent discovery or command changes are needed. The change affects the interactive render loop. The [existing tactical commands](../../tools/mapmaking/tactical_commands.py) still query
the same verified grid.
