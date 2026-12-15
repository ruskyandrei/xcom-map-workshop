### Find an actor from the left toolbar or with Ctrl+F

Moved actor search out of the Map and Prefab menus. The [magnifying glass](../../tools/viewer/web/index.html)
below Frame opens the [same field](../../tools/viewer/web/popups.js) as
[Ctrl+F](../../tools/viewer/web/navigation.js). Reopening selects the previous text so Enter can
advance to the next match. Escape closes the search without changing the selection.
The [toolbar](../../tools/viewer/web/style.css) fits short windows. Updated the
[guide and keys](../../tools/release/guide/guide.html#find-actor) and retook its
[numbered tool strip](../../tools/release/guide/shots/rail.webp) with [take_shots](../../tools/release/guide/take_shots.py).

[Browser checks](../../tools/viewer/tests/browser_documents.py) covered map and prefab search, focus,
Escape, cycling, the Open window's own Ctrl+F, build log links and three window sizes down to 800 × 560.
Also checked the rail lists, node, release, skill texts and repo. Agents still use mapmaker inspect
with --text as in the [editing reference](../../tools/mapmaking/skill/references/editing-a-project.md).
Ran the [inspect tests](../../tools/mapmaking/tests/test_project_edits.py). Only the browser entry
point changed. No game run needed.
