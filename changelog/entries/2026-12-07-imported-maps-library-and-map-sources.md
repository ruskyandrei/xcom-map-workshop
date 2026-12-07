### A library of imported maps, and one source of maps for the editor

The first stage of importing a map (a package from outside the game used like a game map): the library the imports
will fill, and every place that asked the install about a map now asks one module, which answers for the install's
maps as before and for the library's from their folders. Nothing on the page changes yet; there is no Import button.

- The setting `imported` ([settings.py](../../tools/viewer/settings.py)): the library's folder, by default `Imported
  maps` beside the projects folder, as the prefab library is placed. `viewer.py serve --imported <folder>` and
  `build.py --imported <folder>` take another (a test server's scratch folder); the server hands its folder to its
  builds and the build queue's (`BuildRunner(imported=)`, the queue's context), the exporter, Play in game and the
  names service. The doctor checks the folder can be written; the editor log writes it as `<imported>`.
- The library ([map_sources.py](../../tools/viewer/map_sources.py)): one folder a map, `<Name>/<Name>.upk`, the
  levels its records stream that the game lacks, and `map.json` with its records, landing zones and MiniMods lines
  kept as the lines the game reads, naming the map by its library name. `maps`, `package_of`, `stream_file`,
  `records_of`, `landing_zones_of`, `mini_mods_of`, `caches_elsewhere` and `is_imported` answer for a map of either;
  the game's map comes first on a shared name.
- The map list ([viewer.py](../../tools/viewer/viewer.py) `install_catalogue`, [catalogue.py](../../tools/viewer/catalogue.py)):
  a library map is listed under its records' missions (Other with none), counts as one the user can open (outdated
  exports are prepared again, as an install map's), and `/maps.json` says `imported: true`.
- The exporter ([export.py](../../tools/viewer/export.py), [exports.py](../../tools/viewer/exports.py)): `viewer.py
  export <map> --records <map.json or a file of lines> --game <install>` exports a map outside any install with its
  own records; its streams are looked for beside it, then in the install's cooked folders (`stream_package` no
  longer indexes three folders up a short path), and it reads the game's texture caches, script packages and
  shader cache from the install ([package.py](../../tools/viewer/package.py) `Package(caches=)`,
  [piece_flags.py](../../tools/viewer/piece_flags.py) `ScriptDefaults.near`,
  [material_programs.py](../../tools/viewer/material_programs.py) `Programs(elsewhere=)`). The export's flight
  places read the intro the records stream: a map's own copy `CIN_DropshipIntros_<map>` where its records stream one
  (a converted or built map's), else the install's. The server's runner exports a library map that way on its first
  open; the landing lines route takes its own lines where the install has none for it.
- The texture caches' link ([package.py](../../tools/viewer/package.py)): `tfc-folder.txt` may name several folders,
  one a line, looked in in order; `link_caches(folder, caches, *more)` writes them, a linked folder giving the
  folders it names.
- The Build ([build.py](../../tools/editor/build.py)): a base map the install has no file of is the library's
  (`Build.library`); its records, landing zones and MiniMods lines are the library's where the install has none
  (`maps_lines`, `config_lines_of`), its streams the install's or its folder's (`stream_file`, which also finds a
  stream in the base game's folder, where the Build looked in the EW folder alone). The stages read a copy of a
  library base in the work folder whose link names the map's folder and then the install's cooked folder
  (`library_base`); nothing is written in the library. `install_cooked` is the install's cooked folder whatever
  folder the base is in.
- Names ([outputnames.py](../../tools/viewer/outputnames.py)): the library's maps and the streams their folders keep
  are taken (`Claims(imported=)`); a new project on a library map gets the names of the intros its own records
  stream.

Checked: [test_map_sources.py](../../tools/viewer/tests/test_map_sources.py) (a scratch install and library: the
list, files, records, lines, names, the catalogue and the exporter's command, records from a file, the default
folder, links of several folders), `test_a_map_of_the_imported_maps_builds_from_its_folder` in
[test_build.py](../../tools/editor/tests/test_build.py), the `viewer` and `editor` suites. On a test server with a
scratch cache and library: a copy of `URB_Bar` under another name with a hand-written `map.json` was listed under
Abduction as imported, exported on first open (its scene the same as the game map's export but for the name and the
flight places, which the install's intro has for `URB_Bar` alone), opened in the page (headless) with no error, and
a project moving one piece built quick.

Known gaps: the import itself, the page, Play in game, campaign installs and packs of a build on a library map, and
a base of Enemy Unknown's format through the Build are the next stages. A library map is not yet a donor of pieces
to other maps (the All maps panel, a prefab made on one). A variant of a map whose records stream its own landing
copy (`CIN_DropshipIntros_<map>`) streams that copy unchanged, whose case names the base map and not the variant.
