### Keep Find open while comparing matches

Clicking a [result](../../tools/viewer/web/selection.js) frames the actor and highlights its row
while keeping the query, focus and scroll position. Click outside or press Escape to dismiss the list.
Enter and Find still select and close. See the [guide](../../tools/release/guide/guide.html#find-actor).

On Basic Training the first wagon click previously closed the list. With this change, clicking the
two CarWagonGerman rows and returning to the first kept the same scroll position. A click on the
map closed Find, as did opening the Map menu. Checked [map and prefab interactions](../../tools/viewer/tests/browser_documents.py),
including a scrolled list, the toolbar, Escape and the keyboard shortcuts. Also checked node, release,
repo, skill texts and [inspect](../../tools/mapmaking/tests/test_project_edits.py).

This changes only how the browser keeps results open. Agents can still compare matches in a single
mapmaker inspect --text result as in the [editing reference](../../tools/mapmaking/skill/references/editing-a-project.md).
No game run needed.
