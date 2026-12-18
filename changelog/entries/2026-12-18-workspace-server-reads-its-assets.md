### A map maker's workspace server builds with the workspace's own assets

`viewer.py serve` takes `--assets <folder>`, the user's assets folder its Builds capture placed models from (the
default stays the `assets` setting), and the map maker's workspace server is started with the workspace's (the
asset library plan, 22.1): a workspace's settings file that names no assets folder no longer leaves its server
reading the editor's default, the user's own library in Documents.

- [viewer.py](../../tools/viewer/viewer.py) `serve --assets`: given to the server's `BuildRunner` (and so to the
  Preview's prefab tests) and to the build queue's context, which each attempt captures from.
- [workspace_server.py](../../tools/mapmaking/workspace_server.py) `command`: `--assets` names the workspace's assets
  folder as `Workspace.settings()` gives it (its `.mapmaker/assets`, or the folder its settings file names), the folder
  `mapmaker asset` reads; `start` makes it with the other stores.

Checked: [test_workspace_server.py](../../tools/mapmaking/tests/test_workspace_server.py)
`test_the_command_names_the_workspaces_assets` (the command line names the workspace's folder, never the user's, and
follows a settings file that names another); the real server tests start the editor's server with the option
(`run_tests.py mapmaking -k test_workspace_server`). A quick build of a workspace map that places a model, reading the
model from the workspace, is held by the map maker's end-to-end test of placed models (a later entry).

Known gaps: none here.

Agent use: nothing to call; `mapmaker build` of a map that places a model builds it from the workspace's assets
(`mapmaker asset list` shows them), and `viewer.py serve --help` names the option.
