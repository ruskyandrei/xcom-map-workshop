### Map maker: a trial by Codex, and what it found

A fresh Codex session was given a workspace made by a trial release's own `mapmaker.cmd init` and a brief of three
lines (a harbour customs yard at dawn in fog, a covered route between containers and an open one along the quay). It
went by the workspace's instructions and the skill alone and ended with a cleared pier, a generator, a baked build
whose build, cover, play and size checks pass, pictures of the landing and both routes, and nothing published. What
it tripped on is fixed:

- [workspace_server.py](../../tools/mapmaking/workspace_server.py): commands run side by side share one test
  server. A second command waits while the first starts it (it ended as a conflict), and a server a command started
  for itself is stopped by the last command still using it (the first to end stopped it under the others). A server
  started with `server start` stays until `server stop`.
- [piece_sources.py](../../tools/mapmaking/piece_sources.py): `ctx.sources.name(name, prefer=<map>)` takes the
  preferred map's own placing from its prepared scene. The library keeps one placing a piece, in the map that places
  it most, so a base map's own forklift, pallets and crates were answered with another map's. The note for a piece
  taken elsewhere says whether the map places none or is not prepared.
- [play_checks_map.py](../../tools/mapmaking/play_checks_map.py): a route takes `via`, the places it passes in
  turn, which tells two routes between the same ends apart; each way's note gives its moves and how many of its
  tiles have full cover, low cover or none ([cover_checks.py](../../tools/mapmaking/cover_checks.py) `tile_cover`),
  and the answer's data lists its tiles. The freight yard example declares its two ways so.
- [map_pictures.py](../../tools/mapmaking/map_pictures.py): a picture waits for a build of its project that is
  running (it was taken of the build's window).
- [map_doc.py](../../tools/mapmaking/map_doc.py): `d.fog(...)` and `d.colour(...)` change the map's fog and colour
  grade by the game's member names.
- [workspace.py](../../tools/mapmaking/workspace.py): `doctor` no longer says the workspace is ready over a
  warning. [game_scene.py](../../tools/mapmaking/game_scene.py): `maps <words>` says what the words are matched
  against when nothing matches; a missing export's message is no longer cut at a drive letter.
- The skill: when to start and stop the server and which commands may run side by side
  ([SKILL.md](../../tools/mapmaking/skill/SKILL.md)); fog and colour in a generator, with a sample
  ([light-weather.md](../../tools/mapmaking/skill/references/light-weather.md)); a deck is a thin plate
  ([ground.md](../../tools/mapmaking/skill/references/ground.md)).

Checked: the `mapmaking` and `repo` suites; the route report on the freight yard's baked build (the sheltered way 18
moves, the lane 15); the trial release's smoke test, 29 of 29 steps (the installer is 103.3 MB, 26.8 MB more than
0.9.3's).

Known gaps: the trial's map was not seen in the game. Codex ran in its workspace sandbox with local network access
allowed; the files a sandboxed session's server writes into the workspace's cache belong to the sandbox's own
account, and a later session outside the sandbox could not read them (it is told to prepare the map again).
