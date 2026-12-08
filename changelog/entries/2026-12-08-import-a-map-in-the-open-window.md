### Import a map from the Open window, and the imported maps listed there

The third stage of importing a map: the page. The Open window's Maps side brings a map package in from anywhere on
the computer and lists the library of imported maps beside the game's maps.

- The Maps side ([map_browser.js](../../tools/viewer/web/map_browser.js), [index.html](../../tools/viewer/web/index.html)):
  Import… and Remove… at the left of its foot. A map of the library has an `imported` tag by its name, and the
  Imported chip after the mission chips (shown while the library has a map) lists them alone, each under its
  missions. Remove…, for a chosen imported map that is not the open one, asks first, naming the projects on it, then
  takes it out (its folder kept aside in the library, its export left in the cache).
- The import step ([map_import.js](../../tools/viewer/web/map_import.js)): the server's file dialog picks the
  package, and the dialog shows what the server read before anything is copied: the file, its size and a chip for
  Enemy Unknown's format; its Name (the package's, typed only where that is taken, the reason said); Shown as; its
  Missions (ticked from the records found beside it and then fixed, or ticked by hand where none was found: the seven
  kinds a project can add, each with what it needs as its tip); Found beside it (records, landing, textures, streamed
  levels); the notes; and that the map is copied into the library, named with its folder, and nothing goes into the
  game until a project on it is built or played. Import copies it while a bar runs, and the map is listed at once,
  chosen, to be prepared on its first open.
- The parts are the stylesheet's ([style.css](../../tools/viewer/web/style.css)): the dialog, the setup dialog's
  label, the tick boxes, the build window's moving bar, the file dialog's confirm; the keys and focus are every
  dialog's ([modal.js](../../tools/viewer/web/modal.js)).
- The server: the import answers the map as `/maps.json` lists it; a map imported again after its removal opens from
  the export it had, and a map taken out is not listed again when the server starts, though its export stays in the
  cache ([map_import.py](../../tools/viewer/map_import.py), [map_sources.py](../../tools/viewer/map_sources.py)
  `removed_names`, [viewer.py](../../tools/viewer/viewer.py) `install_catalogue`).

Checked: [map_import_test.mjs](../../tools/viewer/tests/map_import_test.mjs) (Found beside it from reads of each kind),
[test_map_import.py](../../tools/viewer/tests/test_map_import.py) and
[test_map_sources.py](../../tools/viewer/tests/test_map_sources.py) (the answer's form, an import again, a removed map
left out of the list), the `viewer`, `node` and `repo` suites; the browser check `import-map`
([browser_import.py](../../tools/viewer/tests/browser_import.py), its file dialog answered by the check) on a test
server: a copy of the install's Bar read and imported with a mission ticked, listed under two missions with its tag,
the Imported chip, a taken name offered another, Remove… asked and done, imported again and opened (prepared on its
first open); the `open-window` and `modals` checks. Pictures of the Open window's imported maps and of the import step
for the converted Gas Station, at full width and 800 wide, looked at beside the mock designs.

Known gaps: a build or a play on an imported map does not yet ship its own landing copy and streams (the next stage).
The guide does not tell of the import yet.
