### Share the wall, floor and ground sample painter

[Picker samples](../../tools/viewer/web/made_looks_wiring.js) and
[saved looks](../../tools/viewer/web/saved_look_wiring.js) now share one painter through
[app.js](../../tools/viewer/web/app.js). This removes 20 net shipped lines and keeps the
saved look's face and zone preparation separate. Only browser cards changed. Agent look
selection, project state and discovery use the same commands and data.

The [card tests](../../tools/viewer/tests/sample_pictures_test.mjs) check both sides of
each type of wall, material and geometry reuse and the rotation centre. Nine targeted Node
files, repository checks and the looks, saved-looks, made-prefab, look-undo and free-handles
browser checks passed. The browser checks included save, import into a second library and
a Quick build readback. The first run timed out on a dialog and one test map needed
preparing. Both passed on fresh test servers after preparation. No in-game check.
