### The map maker's command, workspace and test server

The first stage of shipping map making for users' AI agents: a command an agent runs, a workspace it works in and a
test server of the workspace's own.

- [mapmaker.py](../../tools/mapmaking/mapmaker.py) is the command (`python -B tools/mapmaking/mapmaker.py`, and a
  workspace's own `mapmaker.cmd`). Each command answers with one result
  ([command_results.py](../../tools/mapmaking/command_results.py)): short words by default, one versioned JSON object
  with `--json`, and an exit status of 0 (ok), 1 (a check failed), 2 (usage), 3 (a conflict) or 4 (something missing).
  Warnings, things to judge by eye and skipped checks are listed apart, and a fault of the tool itself is never a
  clean answer.
- [workspace.py](../../tools/mapmaking/workspace.py): `init <folder>` makes a workspace in a new or empty folder
  outside the editor and the user's stores: the skill for Codex and for Claude Code (the same files twice),
  `AGENTS.md`, `CLAUDE.md`, `README.md`, a launcher, a lessons file and stores of its own. `skill update` previews and
  applies the editor's newer files, replacing only those still as the editor wrote them; a file changed by hand is
  kept and the newer text put in `.mapmaker/incoming`. `doctor` checks the editor it is bound to, the game, the
  browser and the server.
- [workspace_server.py](../../tools/mapmaking/workspace_server.py): `server start`, `status` and `stop` run the
  editor's own server on a free test port with every store inside the workspace, Play in game off, and a lock against
  a second starter. A server is the workspace's only when its process, its settings file and its projects folder all
  agree; another listener is never used or stopped. The server gains `serve --stop-token`
  ([viewer.py](../../tools/viewer/viewer.py)): `POST /server/stop` with that token ends a test server as closing it
  would; a server started without one, the main one among them, has no such route.
- [editor_client.py](../../tools/mapmaking/editor_client.py) asks an editor on this computer only, follows no
  redirect and keeps a refusal apart from no answer. [page_runner.py](../../tools/mapmaking/page_runner.py) opens the
  editor's page headless in the installed Edge on a test server only, and its probe tells a missing driver, an Edge
  that will not start and a browser without WebGL2 apart. [map_runs.py](../../tools/mapmaking/map_runs.py) keeps a
  map's folder and its runs, and refuses a built package that is no longer the run's.

Checked by the new `mapmaking` suite (`python -B tools/run_tests.py mapmaking`: 50 tests), which starts the real
server on a made-up game folder and an empty cache, passes over a foreign listener, refuses to stop a busy or a
swapped one, cuts an update short and finishes it, and runs the launcher from another folder with a path holding a
space and an accent. The `repo` suite passes.

Not here yet: the commands that make and check a map, the skill's text and the release's packaging. They follow on
this branch.
