### The map maker lays out, compiles and builds a map

The second stage of map making for users' AI agents: from a base map to a verified quick build, all in the
workspace's own stores.

- [game_scene.py](../../tools/mapmaking/game_scene.py): `maps`, `prepare <map>` (a map exported by the workspace's
  server and the piece library read, both with bounded waits; a map the install lacks is named and nothing is taken
  in its place), `library <words>` and `scene buildings <map>`. Searches take plain words, since a `.cmd` launcher
  mangles pattern signs.
- [page_steps.py](../../tools/mapmaking/page_steps.py): the steps only the page can take, each checked through the
  server afterwards. `new <map> "<name>"` clears a base map with the editor's own Clear map and keeps the saved
  document as the base every generation starts from; `prefab from-building` saves what stands in a building's floor
  boxes with the editor's own Save as prefab and adds the building's floors to the prefab; a paste puts the prefab's
  own corner at a place at any turn and fails, saving nothing, when a piece is left out.
- [piece_sources.py](../../tools/mapmaking/piece_sources.py): `sources resolve` and `looks`. A piece named by a
  generator is resolved through the server's library and measured by the editor's own prefab measure, and kept in
  the map's `sources.json` with its package's hash and the tool's version; a stale entry is resolved again.
- [map_doc.py](../../tools/mapmaking/map_doc.py) is the document a generator builds: copies, made walls, floors and
  ground, cover blocks, lights, effects and groups in the shapes the editor saves, placed from the map's own grid
  origin, nothing rounded, its ids and names kept on the document.
- [map_generator.py](../../tools/mapmaking/map_generator.py): `generate <key>` runs the map's `generator.py` in a
  process of its own with the editor's Python (its folder on the path for helpers beside it), saves the document
  with the revision it started from, lets the page paste the prefabs, reads the saved project back into a new run
  and says whether the layout equals the last one. A project changed in the page since the last generation is kept
  in the run before it is replaced.
- [map_runs.py](../../tools/mapmaking/map_runs.py): `compile <key>` compiles the saved file's own bytes with the
  editor's compiler as a Build does; `build <key> [--quick]` builds through the project's Build route or the build
  queue, waits, and records the package on the run only when it is that attempt's, of that revision; `runs <key>`.

Tried on a Long War Rebalance install from an empty workspace: a cleared Trainyard, two box cars saved as prefabs and
pasted (one turned a quarter), crates and a cover block, compiled and quick-built in about a minute in all, and the
same layout on a second run. Their offline tests are being written; the first stage's 50 tests and the `repo` suite
pass.
