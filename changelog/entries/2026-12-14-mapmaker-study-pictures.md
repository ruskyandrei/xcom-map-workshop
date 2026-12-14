### Map maker: studying a game map, and pictures

- [scene_study.py](../../tools/mapmaking/scene_study.py): `scene pieces` (what a prepared map places, by kind, in a
  box, each placing), `scene plan` (its tile grid as text, level by level: floors, buildings, cover, spawns,
  landings), `scene kit` (the pieces its buildings are made of and how they are laid), `scene find` (which prepared
  maps and library entries place a thing), `scene near` (what the game dresses a piece with) and `scene left` (what a
  cleared project still has of its base, on the grid and outside it).
- [map_pictures.py](../../tools/mapmaking/map_pictures.py): `shots top | sides | floors | fronts | eye | sheet |
  marked <key>` of a saved project, `shots prefab`, and `shots map` of a game map as it ships, taken headless on the
  workspace's server. Cameras are fitted from the grid; overheads have the plan's own orientation, a wide grid also
  in sections, spawns and the no-spawn area drawn small. A picture waits for the look's shaders and two drawn frames,
  not for a count of seconds. Each set has a contact sheet and a list in the marked shots' format, and says which
  look it used: they are the editor's preview, not the game.
- [page_runner.py](../../tools/mapmaking/page_runner.py): the prefab builder is opened without a map and waited for
  by its own pieces (the wait called a value as a function and never passed).
- Tests: [test_scene_study.py](../../tools/mapmaking/tests/test_scene_study.py),
  [test_map_pictures.py](../../tools/mapmaking/tests/test_map_pictures.py) (45; one class takes real pictures of a
  game map with the install checks).

Checked: the tests, and every command by hand on the real game (two prepared maps, a small generated yard with a
pasted prefab); each picture set takes 6 to 16 seconds.

Known gaps: `shots marked` does not picture a prefab's test stage. An eye view from the landing shows the
Skyranger's own landing piece across its foot.
