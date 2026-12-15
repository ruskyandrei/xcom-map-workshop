### Find pieces by the mesh name in the inspector

[Find](../../tools/viewer/web/index.html) now matches part or all of the displayed mesh name in
maps and prefabs, ignoring case. [Selection](../../tools/viewer/web/selection.js) checks a piece's
components before counting the actor once and shows the matching mesh alongside its actor.
An exact actor name or path still takes priority. Build log links still use only actor names.
See the [guide](../../tools/release/guide/guide.html#find-actor).

On Basic Training, searching for `car` first found nothing. It now cycles through ten actors
including the two CarWagonGerman bodies. Checked both bodies by mesh and the red wagon by
partial actor name and full path. The map stayed unchanged. The [browser test](../../tools/viewer/tests/browser_documents.py)
failed before the change and passed on a map and a saved prefab afterwards. It also checks
a finished Build log link. Ran node, release, skill text and repo checks. No game run needed.

Agents already have the mesh filter in [mapmaker inspect --text](../../tools/mapmaking/project_edits.py).
Updated the [editing reference](../../tools/mapmaking/skill/references/editing-a-project.md)
and verified a mixed-case part of SedanBody in the [command test](../../tools/mapmaking/tests/test_project_edits.py).
