### Imported maps' pieces in the page: the Imported tag, Remove's question, an import's listing

The page's side of imported maps lending their pieces.

- All maps ([library.js](../../tools/viewer/web/library.js)): a piece whose source is an imported map carries an
  **Imported** tag (its title names the map), its line and its title name that map by its label, and so does the
  **From any map** list; the search finds a piece by its imported map's label. A map just imported is listed by a
  scan of it alone, which the panel follows as a scan ("Listing the pieces of ..., which you imported"). The
  library's status gives the imported maps' labels and the map a merge lists
  ([library.py](../../tools/viewer/library.py) `LibraryRunner.status`, `labels`).
- Remove… ([map_browser.js](../../tools/viewer/web/map_browser.js)) asks first, naming the projects on the map and now
  the projects that place pieces of it and the prefabs that hold pieces of it: those still open and show the pieces,
  and a Build leaves each one out with a message until the map is imported again. The server lists them
  (`GET /maps/<id>/uses.json`, [map_import.py](../../tools/viewer/map_import.py) `Imports.uses`, `pieces_of`; the
  removal's answer carries them too, [viewer.py](../../tools/viewer/viewer.py)). An import's answer says its pieces
  are being listed. The words are [map_import.js](../../tools/viewer/web/map_import.js)'s (`removeQuestion`,
  `removedWords`, `importedWords`).

Checked: [map_import_test.mjs](../../tools/viewer/tests/map_import_test.mjs) (the words with nothing using the map, a
project on it, projects and prefabs using its pieces, many named, once removed, and an import's answer),
[test_map_import.py](../../tools/viewer/tests/test_map_import.py) (the records that name a map's pieces counted, the
uses route and the removal's answer), [test_library_imported.py](../../tools/viewer/tests/test_library_imported.py)
(the labels and a merge named in the status); the `viewer`, `node` and `repo` suites. The new browser check
([browser_lending.py](../../tools/viewer/tests/browser_lending.py), `browser_smoke.py --projects --only
imported-pieces`, headless) passed on a test server with a scratch library: All maps tagged a piece of the converted
Gas Station Imported with its label, Remove… on that map named the project and the prefab that use its pieces and
Keep it kept it, and a copy of the Bar imported through the route was followed by the panel while its pieces were
listed, merged, then taken out by Remove… and dropped from the index at once. On the same server, removing the
imported built map whose two pieces a Bar project places made that project's next Build stop (nothing else in it to
build), naming both pieces as donor-missing; the same file imported again and the project built with both.

Known gaps: none of this changes a project or prefab that uses a removed map's pieces: they stay as saved.
