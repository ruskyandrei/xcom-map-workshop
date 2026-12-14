### Map maker: a map the user imported into the editor is told apart and read by its hash, whole or not at all

A project the user made on a map they imported into the editor (not a map of the game) can now be worked on in a
workspace: the fetch says the map is an imported one and names the step that copies it, and that step reads only that
map's files from the user's editor, each by its hash, and nothing else.

- The editor ([map_import.py](../../tools/viewer/map_import.py) `shared`, `shared_file`;
  [viewer.py](../../tools/viewer/viewer.py) `handle_imports`, `send_file`): two read routes. `GET
  /maps/<name>/imported.json[?sha256=<digest>]` lists the files the map's `map.json` names (its package, landing
  copies, texture caches and `map.json`) with their sizes and SHA-256, and those of them that are not there (or not a
  plain file name) apart; `GET /maps/<name>/imported/<file>?sha256=<digest>` sends one of those files, hashed first.
  Any other name or path is refused (404 `import-file`), other bytes than the hash (409 `import-changed`, with the hash
  found), a map the library lacks (404 `import-missing`), any other method (405). Nothing is written; the page is
  unchanged.
- [editor_client.py](../../tools/mapmaking/editor_client.py) `download`: a file streamed into a new file and hashed on
  the way, taken away again on other bytes, a refusal or no whole answer; never written over one that is there.
- [editor_reads.py](../../tools/mapmaking/editor_reads.py): `mapmaker fetch-map <map> --sha256 <digest> --editor
  [<url>]` copies an imported map of the user's editor into the workspace's own imported maps under its own names
  (package and companion files as the editor keeps them), file by file into a hidden folder, read back as a library
  entry and moved into place whole; `.mapmaker/fetched-maps/<map>.json` records the hashes and the editor. It refuses a
  name that is not a map's, a hash that is not one and a map of the game (`mapmaker prepare` reads those), and stops
  with nothing copied on: no such imported map (`no-import`), another file than the hash (`import-changed`, also when
  a file changes while it is copied), a file its record names that is gone (`import-incomplete`), an editor that serves
  no imported maps (`old-editor`) and a folder of that name in the workspace that holds other files (`import-taken`).
  Each such answer names what is missing, how the user provides it and what can't run until then (`missing`,
  `provide`, `blocked`). The same map fetched again writes nothing. Its next step is `mapmaker prepare <map>`, after
  `mapmaker server stop` when the workspace's server is running (it lists imported maps as it starts).
  The needs of a fetched project or prefab now ask the user's editor of a map the game lacks: the row says `origin`
  imported and its `files`, and is missing with the `fetch-map` line then `mapmaker prepare`, unavailable with the
  missing file named when the user's folder lacks a companion file, or unavailable "could not say" when the editor
  serves no imported maps; never present, nor an empty map.
- Texts: the [skill](../../tools/mapmaking/skill/SKILL.md) and the workspace's
  [AGENTS.md](../../tools/mapmaking/templates/AGENTS.md) list `fetch-map` among the commands that talk to the user's
  editor and only read there; [published-projects.md](../../tools/mapmaking/skill/references/published-projects.md)
  says the way; [editor contracts](../../research/editor-contracts.md) section 23 states the routes and the copy;
  [ARCHITECTURE.md](../../ARCHITECTURE.md) the module's place.

Checked: [test_map_import.py](../../tools/viewer/tests/test_map_import.py) `SharedReads` on a scratch library through
the routes: the files and hashes listed, each file sent by its hash in any case of the map's name, a wrong hash
refused for the map and a file, a file asked without or with a broken hash refused, a file of the folder its record
does not name and paths out of the folder (`..`, encoded slashes and backslashes) refused, a POST refused, a missing
landing copy and a path in the record said missing, the library's files unchanged.
[test_editor_reads.py](../../tools/mapmaking/tests/test_editor_reads.py) on two real editor servers: a project on a
map the user imported, found (`projects --editor`, `prefab list --editor`), fetched into a workspace with an empty
cache (the base said imported and missing, with the `fetch-map` line), the map copied byte for byte under its own names
with no scratch left and its record kept, then missing with `mapmaker prepare` and present once exported, copied again
writing nothing, the user's stores (projects, prefabs, imported maps) unchanged throughout; a wrong hash, a bad name,
a bad hash and a map of the game refused; a package changed while it was copied (through a proxy) stopping with
nothing kept; an editor without these routes (a proxy answering 404 without a code) said as such by `fetch-map` and as
"could not say" in the needs; a companion file gone from the user's folder stopping `fetch-map` with the file, the
way to provide it and what can't run, and the needs naming it; a map the user's editor lacks; a workspace folder of
the name with other files left as it was. [test_editor_client.py](../../tools/mapmaking/tests/test_editor_client.py):
a download in blocks, an existing file kept, other bytes, a refusal and no answer leaving no file. The mapmaking,
viewer and repo suites passed.

Agent use: `mapmaker --help` lists `fetch-map` with its direction; a fetch's `data.needs` row for an imported map
gives `origin` imported, its files and the `fetch-map` line as its next step, and the stops give `missing`,
`provide` and `blocked` as data. The skill's list of what reaches the user's editor names it, and
published-projects.md says when to use it; the tests run it through `mapmaker.main` as an agent does.

Known gaps: a donor that is an imported map of Enemy Unknown's format does not lend its pieces to the piece library,
so it stays missing after `mapmaker prepare`; the answer does not yet say why. A map is copied from the user's editor
only; one the user hands over as files is put into the workspace by hand.
