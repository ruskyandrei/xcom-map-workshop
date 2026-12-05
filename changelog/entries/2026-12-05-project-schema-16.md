### Project schema 16

The project document's version is 16 ([projects.py](../../tools/viewer/projects.py),
[compiler.py](../../tools/editor/compiler.py), [project.js](../../tools/viewer/web/project.js)): a mission level's
objects edited further (a stream override's `box` and `values`, an added record of kind `radar` copying one of a
level's arrays) and a landing zone's `mission` naming the mission level whose own landing it stands for (the EXALT
missions plan). A project of schema 1 to 15 opens and builds as before, and saves as 16. The tests that name the
version, and the twin constants, are brought up to date; the version refused as too new is 17.

Checked: the node and editor suites, the viewer's project store tests.
