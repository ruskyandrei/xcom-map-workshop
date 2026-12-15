### Move the camera through Find results with the arrow keys

In [Find](../../tools/viewer/web/selection.js), Up and Down now select and frame the result
immediately, keeping the search field focused and the row in view. Typing still only filters.
See the [guide](../../tools/release/guide/guide.html#find-actor).

On Basic Training, Up from the first car previously highlighted the last row without picking it.
Checked both directions, wrapping, the camera targets of both wagons, no matches and Escape.
The [browser test](../../tools/viewer/tests/browser_documents.py) compares the actors and camera
targets with clicks on two ladders and checks a prefab light. Also checked node, release and repo.

Only the editor's keyboard interaction changed. Agents still list candidates with mapmaker inspect
and --text as in the [editing reference](../../tools/mapmaking/skill/references/editing-a-project.md).
Checked the [inspect command](../../tools/mapmaking/tests/test_project_edits.py) and skill texts.
No game run needed.
