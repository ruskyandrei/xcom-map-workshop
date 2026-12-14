### Map maker: a workspace server that exports no maps is stopped after its command

A workspace's test server whose game folder's map list can't be read (no DefaultMaps.ini, as on a stand-in game
folder) lists the maps its cache holds and exports none: it answers a map's `export.json` with 404. Before a stop the
map maker asks whether the server is preparing a map, and took that 404 for a failure: every command that started a
server for itself (a `patch apply`, say) ended with exit 1, "the editor refused GET /maps/<map>/export.json: This server
does not export maps", after its work was done and saved, and left the server running; `mapmaker server stop` failed
the same way and could not stop it.

- [workspace_server.py](../../tools/mapmaking/workspace_server.py) `busy`: a server that exports no maps (its
  `export.json` answers 404) is preparing none.

What failed before: the new test below, a session on a server whose cache holds an export, ended in that
`EditorError` from `busy` and left its server running. Found running the release smoke test's new step on a trial
release (a stand-in game folder): the change list was saved (its record `done`, the copy's next revision) while the
command answered exit 1.

Checked: [test_workspace_server.py](../../tools/mapmaking/tests/test_workspace_server.py)
`test_a_server_that_exports_no_maps_is_stopped_after_its_command` (a real server on a made-up game, its cache holding
an export: the map listed, `busy` empty, the session's server stopped and its port free); the `mapmaking` suite.

Agent use: no command or text changed: `mapmaker patch apply`, any command that starts the workspace's server for
itself, and `mapmaker server stop` now end as their work did on such a game folder; the release smoke test's step 5b
runs `patch apply` that way from the packaged tools.
