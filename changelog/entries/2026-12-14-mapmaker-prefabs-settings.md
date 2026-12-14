### Map maker: prefabs of a generator's own, prefab checks and tests, and the map's settings

- [prefab_doc.py](../../tools/mapmaking/prefab_doc.py): a prefab written as a document, as a project is
  (`ctx.prefab(name, tiles)` in a generator): copies, made walls, floors, ground and shells, cover, lights, effects,
  buildings and groups, checked by the editor's own rule before it is sent and saved with the revision it had, so a
  prefab changed by hand in between is a conflict. The same generator writes the same prefab.
- [prefab_commands.py](../../tools/mapmaking/prefab_commands.py): `prefab paste <key> <prefab> <x> <y> [z]` (the
  page pastes; the run records what the paste made), `prefab unpaste` (takes out exactly that), `prefab check` (the
  editor's size and test-stage checks, under the prefab's own names) and `prefab test [--quick]` (a build on the
  editor's test stage, never played; a lost answer asked again with the same request).
- [map_settings.py](../../tools/mapmaking/map_settings.py): `settings time <key> <hours>` drives the page's own time
  bar, sun dial and day or night choice and holds the saved time to what was asked; `settings show` lists a map's
  time, fog, sound, missions, landings and spawn rule beside the base map's; `settings sound` and `settings sounds`
  choose the background sound.
- [workspace.py](../../tools/mapmaking/workspace.py): a workspace gets the worked examples the examples list names.
- [mapmaker.py](../../tools/mapmaking/mapmaker.py): every family built so far is offered.
- KB-77 and F-395 are new ([KNOWN-BUGS.md](../../KNOWN-BUGS.md),
  [findings-register.md](../../research/findings-register.md)): a prefab with walls, floors or ground made from
  numbers is measured by their donors' meshes.
- Tests: [test_prefab_doc.py](../../tools/mapmaking/tests/test_prefab_doc.py),
  [test_prefab_commands.py](../../tools/mapmaking/tests/test_prefab_commands.py),
  [test_map_settings.py](../../tools/mapmaking/tests/test_map_settings.py) (51; one class on the real game runs with
  the install checks).

Checked: the tests; on the real game a prefab made from numbers was saved, checked, tested quick, pasted into a
cleared map and taken out again (the project as before but for the server's own fields), and the time set to 19:30
and to 7:45 with a sun heading and night, each read back exactly.

Known gaps: a prefab pasted by a generator has no paste record, so `prefab unpaste` cannot take it out (generate
again without it). One paste in one run waited the full time on the page's opening and did not happen again.
