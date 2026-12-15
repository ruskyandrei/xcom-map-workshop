### Find actors from the map menu and remember browser defaults

[Find](../../tools/viewer/web/selection.js) in the Map or Prefab menu selects and frames a piece,
light or effect. Full paths and exact names take priority. Repeat a partial lookup for the next hit.
The [finished build log](../../tools/viewer/web/build_play.js) links matching actor names.
[Settings](../../tools/viewer/web/index.html) offers two independent [preferences](../../tools/viewer/web/storage.js)
for Snap, Look and Scene together, and Enable saving. Both start off. Required saving still wins.

[Browser checks](../../tools/viewer/tests/browser_documents.py) exercise lookup at three widths, a simulated
failed build, preference changes, Play without launching and resets across reloads.
Checked storage, guide and repo. See the [guide](../../tools/release/guide/guide.html#map-menu).
[Agents](../../tools/mapmaking/skill/references/editing-a-project.md) use mapmaker inspect --text with
the actor name, covered by the [command test](../../tools/mapmaking/tests/test_project_edits.py).
Browser preferences leave workspace operations and game permissions unchanged.
The log links names that match loaded actors. Removed actors cannot be framed.
