### Map maker: tests of the generator's modules, and what they found

The modules a generation runs through get their offline tests, on a made-up export, a stand-in piece library and the
editor's real project store:
[test_game_scene.py](../../tools/mapmaking/tests/test_game_scene.py),
[test_piece_sources.py](../../tools/mapmaking/tests/test_piece_sources.py),
[test_map_doc.py](../../tools/mapmaking/tests/test_map_doc.py) (every record checked by the editor's own rules),
[test_map_generator.py](../../tools/mapmaking/tests/test_map_generator.py) (real child processes, a real conflict),
[test_map_runs.py](../../tools/mapmaking/tests/test_map_runs.py) (quick and baked builds, a lost answer, a stopped
queue, a stale package), [test_page_steps.py](../../tools/mapmaking/tests/test_page_steps.py) (the page's scripts
parsed by Node, and one class on the real game that skips, saying why, without a game, the page's three.js or a
headless Edge); helpers in [spine_fixtures.py](../../tools/mapmaking/tests/spine_fixtures.py).

Fixed with them:

- [game_scene.py](../../tools/mapmaking/game_scene.py): a wait for another map's export that ran out ended as a fault
  of the tool; it is a failed command that says to run it again.
- [map_doc.py](../../tools/mapmaking/map_doc.py): two cover blocks given the same piece put it in two groups (it
  broke with one of them only); they are one group now. `at_tile` without a height stands on the grid's own bottom,
  which is not 0 on every map.
- [map_runs.py](../../tools/mapmaking/map_runs.py): the tenth run of one second sorted before the ninth.
- [page_steps.py](../../tools/mapmaking/page_steps.py): a paste the page did not answer for is a failure.

Checked: the six files (94 tests), the class on the real game among them: prepare, new, a prefab from a building, a
generator with pastes run twice, compile and two quick builds, the pasted pieces' places held to 0.05 units.
