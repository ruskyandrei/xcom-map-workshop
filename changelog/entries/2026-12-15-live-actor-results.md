### List matching actors as you type

The [Find box](../../tools/viewer/web/index.html) lists clickable results under the field after
two characters. [Selection](../../tools/viewer/web/selection.js) counts each actor once, shows
the mesh and actor names together and draws a short window of rows as the list scrolls.
Typing and the arrow keys leave the camera and selection alone until a click, Enter or Find.
The [popup](../../tools/viewer/web/popups.js) refreshes through the [page](../../tools/viewer/web/app.js)
on reopening and highlights the next match. The [stylesheet](../../tools/viewer/web/style.css)
keeps the field in place while typing and leaves room for results in a short window.

Checked [browser behaviour](../../tools/viewer/tests/browser_documents.py) on a map and in prefabs,
including the two-character threshold, no matches, clicking a particular row, keyboard selection,
scrolling, reopening, Escape and the Build log. On Basic Training, `car` listed ten matches.
Clicking the wagon with actor ID XComLevelActor_339 framed that wagon. Reopening highlighted
XComLevelActor_344. No edits were recorded. Also checked the toolbar lists, node, release and repo.

The [guide](../../tools/release/guide/guide.html#find-actor) and [editing reference](../../tools/mapmaking/skill/references/editing-a-project.md)
describe the list. Agents can already list candidates and their targets with mapmaker inspect
and --text. Checked [inspect](../../tools/mapmaking/tests/test_project_edits.py) and the skill texts.
This changes browser interaction only. No game run needed.
