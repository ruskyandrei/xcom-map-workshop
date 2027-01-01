### Clear one EXALT mission layout

**Clear EXALT** in [Views > EXALT](../../tools/viewer/web/exalt_wiring.js) clears the selected
mission's hold areas, operative start, radar arrays and reinforcement points, including copies,
in one undo step. The landing, evac, scenery choices and other missions stay. The list offers
Place and Restore for cleared objectives. **Show deleted** reveals original arrays and points
for individual restoration. It starts off and a clear switches it off. The
[getting started guide](../../tools/release/GETTING-STARTED.md) describes how to start again.

[Layout rules](../../tools/viewer/web/exalt_list.js) drop placements from an added mission and
mark a kept mission's originals deleted. The [record reader](../../tools/viewer/web/stream_records.js)
and [project loader](../../tools/viewer/web/document_state.js) recognise missing objectives on
reopen. [Markers](../../tools/viewer/web/spawns_wiring.js) and [streamed capture models](../../tools/viewer/web/cutaway.js)
disappear together. Build still requires a complete layout.

Agents find the selected level with `mapmaker features <key> exalt --json` and the
[exalt-clear operation](../../tools/mapmaking/map_features.py) in
[patch help](../../tools/mapmaking/change_lists.py), [the generator API](../../tools/mapmaking/map_doc.py)
and the [shipped skill](../../tools/mapmaking/skill/references/features.md). Supply replacements
in the same change list, then inspect the parts and copies again. [Agent tests](../../tools/mapmaking/tests/test_project_edits.py)
check that an incomplete patch leaves the project untouched and share
[kept and added cases](../../tools/viewer/tests/exalt_clear_cases.json) with the
[page tests](../../tools/viewer/tests/exalt_list_test.mjs).

[Browser checks](../../tools/viewer/tests/browser_exalt.py) covered Police Station, Liquor Store
and Bar, including undo, redo, reopening and placing required parts. An independent review
compared private before and after views at 1280, 1024 and 800 pixels and in a short window.
It caught the checkbox taking focus from immediate undo, the [header](../../tools/viewer/web/piece_status.js)
counting deletions as moves and a reinforcement point reporting a base spawn warning. Rechecked
the fixes with the pointer and keyboard. Targeted page, compiler, mapmaker and repository checks
passed. No battle run was needed for the editor action. The game writer is unchanged.
