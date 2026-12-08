### Imported maps lend their pieces

A map of the library of imported maps (one of Enemy Within's format) is a donor of the library of pieces after the
game's maps: the Add panel's All maps lists its pieces, and a project on any map places them and builds them, as it
places a game map's.

- The donors ([library.py](../../tools/viewer/library.py) `donors`, `imported_donors`, `lends`): the install's maps,
  then each map of the library of imported maps whose name the install lacks. Every reader of a donor's file finds it
  through that list (`share`, `shared_for`), and opens a library map with the install's cooked folder for the game's
  texture caches; a map in neither says so (`donor-missing`: "neither the game install nor your imported maps have a
  map ...", [piece_lookup.py](../../tools/editor/piece_lookup.py)). The Build gives the compiler's library and the
  transplanter the library of imported maps ([build.py](../../tools/editor/build.py),
  [transplant.py](../../tools/bake/transplant.py) `donor_file`, `--imported`), and so do a prefab's test
  ([prefab_stage.py](../../tools/editor/prefab_stage.py), [prefab_tests.py](../../tools/viewer/prefab_tests.py)), the
  cache filled ahead ([precache.py](../../tools/viewer/precache.py)) and the library command
  ([viewer.py](../../tools/viewer/viewer.py) `library scan|piece --imported`).
- The index: a game map's copy of a piece is always its exemplar; a piece only imported maps place is listed with one
  of them as its source (`source.imported`, and the donor `imported`). What an entry says of the piece that can differ
  between copies (its size, whether it is hidden, an effect's fields) is now its exemplar's, for game maps too.
- A map imported is scanned alone and merged into the index in the background (`merge_donor`, `scan --only <map>
  --merge`, the server's `LibraryRunner.merge`, called by [map_import.py](../../tools/viewer/map_import.py)); a map
  removed leaves the index at once with the entries only it placed (`drop_donor`, `LibraryRunner.drop`). Each imported
  map's scan is kept beside the index (`<cache>/library/imported/<map>.json`) for that. Where a removal can't be done
  alone (no kept scan) the index is left as it was and says it is out of date, as before; the index also counts a
  library map imported, removed or replaced as out of date (`stale`).

Checked: [test_library_imported.py](../../tools/viewer/tests/test_library_imported.py) (an imported copy adds no
exemplar; a piece only an imported map places is listed with it; merging and taking out one map in any order gives the
index a scan of every donor gives; what can't be done alone changes nothing; the kept scans, a re-import and the
runner's merge and drop; the donors, a donor's file and `donor-missing` on a scratch install and library),
[test_build.py](../../tools/editor/tests/test_build.py) (the compiler's library and the transplanter told of the
library), [test_transplant.py](../../tools/bake/tests/test_transplant.py) (the police station copied into a scratch
library under another name lends its lamp to the bar), [test_precache.py](../../tools/viewer/tests/test_precache.py);
the `viewer`, `editor`, `bake`, `upk`, `node` and `repo` suites (the editor log's failing-route test failed once while
the computer was busy, and passed in three runs after). On a test server with a scratch cache and library: a
project on the Bar with a made ground and a made fracturing wall built quick, its package imported, the import's
background merge listing the made wall and the made ground with the imported map as their source (the other 286
recipes it places stay the game's); a second project on the Bar placing both built quick, the Build bringing the two
pieces from the imported map, and the built map read back with the game's schema with no failure. The imported built
map of an earlier check lends nothing of its own (all 978 of its pieces are the game's). Removing the imported map
took it and its two entries out of the index at once; importing the same file again brought them back.

Known gaps: a map of Enemy Unknown's format lends nothing yet. Remove's warning does not yet name the projects and
prefabs that place pieces of the map, and the Add panel shows no `imported` tag.
