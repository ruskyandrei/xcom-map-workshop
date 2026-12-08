### Builds and plays on an imported map in the game

The fourth stage of importing a map: a project on a map of the library of imported maps goes into the game as a
project on a game map does (Play in game, the project manager's install for campaigns, a map pack), and an imported
map plays alone with no project. The game has no record of such a map, nor its own landing copy and streams.

- The Build ([build.py](../../tools/editor/build.py)): a base's own copy of an intro (`<intro>_<map>`: a converted
  map's or a built map's landing copy) is the intro its records stream, copied for the variant as the game's intro is
  (its case for the base named for the variant, the Skyranger's place and flight as set), under
  `<intro>_<variant>`; every other stream of its records that the install lacks (a built map's stream copies) ships
  with the build under the variant's name ([intro_copy.py](../../tools/bake/intro_copy.py) renaming what names the
  base, else copied as it is). Its manifest carries the base's records (`source.imported`, `source.records`), so
  what installs it needs nothing from the library. The names a build writes and claims follow
  ([outputnames.py](../../tools/viewer/outputnames.py) `copy_name`).
- Installs ([installs.py](../../tools/viewer/installs.py)): a build on an imported base has its record after the last
  map record and its landing lines (the base's, from the Build) at the end of the file; for campaigns it always goes
  in beside, as there is nothing of the game's to replace, and the mission warnings give no advice to replace it.
  The project manager offers Additional alone for it ([manager.js](../../tools/viewer/web/manager.js), Replace off with
  the reason as its tip); a map pack puts it beside, and its scripts' classic install puts its records after the map
  records and its landing lines at the end ([manager.py](../../tools/viewer/manager.py),
  [pack_scripts.py](../../tools/viewer/pack_scripts.py)).
- Play in game of an imported map alone ([play.py](../../tools/viewer/play.py), `installs.install_library_map`): the
  map, the streams its folder keeps and its record (out of rotation) and landing lines go into the install as a
  build's do for a play, under play names, and come out again when the game closes or with Remove from game. A texture
  cache kept beside the map is not shipped, and the play says so. The Play item's tip and the play's message say it is
  the imported map ([build_play.js](../../tools/viewer/web/build_play.js), [play.js](../../tools/viewer/web/play.js)).
- Import ([map_import.py](../../tools/viewer/map_import.py)): a built map's records found in its build's manifest come
  in or out of rotation as installing that build for campaigns puts them (the Build writes its own lines out of
  rotation, for plays), where the install is known.

Checked: [test_imported_maps_in_game.py](../../tools/viewer/tests/test_imported_maps_in_game.py) (a project on an
imported map played, installed for campaigns either way asked and taken out byte for byte, packed beside and installed
by the pack's scripts as by the editor; the imported map alone played under play names and taken out byte for byte;
the copies' names), [test_build.py](../../tools/editor/tests/test_build.py) (an imported base's own landing and
streams ship under the variant's names), [test_map_import.py](../../tools/viewer/tests/test_map_import.py) (a built
map's records in rotation as a campaign install puts them); the `viewer`, `editor`, `node` and `repo` suites. On a
test server with dry plays into the lab copy: a quick Build of a project on a built map imported (the editor's Fast
Food build) made its landing copy from the map's own (the base's case renamed, the Skyranger's place set) and shipped
its two stream copies; Play in game of that project, of the built map alone and of the converted Gas Station alone
each staged its files, record and landing lines under play names, and Remove from game left the install's files as
they were before; a map pack of the project put it beside with its copies; the project manager showed Replace off
for it.

Known gaps: not played in the game yet. A play of an imported map whose texture cache stays beside it (a map of Enemy
Unknown's format not converted) runs without those textures.
