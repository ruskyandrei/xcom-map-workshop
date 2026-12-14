### `mapmaker needs <key>`: what a map needs of the maps it is made of, asked again without fetching

After `mapmaker fetch` listed missing maps and a trial agent ran the `mapmaker prepare` it named, nothing said the
needs were settled short of fetching the project again.

- [editor_reads.py](../../tools/mapmaking/editor_reads.py): a new read-only command, `mapmaker needs <key>
  [--editor [<url>]]`. It judges the map's working copy against the workspace as the fetch does (the same
  `project_needs` rows: present, missing with the step that makes it, changed, unavailable), says each, and gives
  `data.settled` (all of it here) and the steps still to run, then itself again. The donors of the prefabs the project
  pasted are read from the workspace's own library (a prefab it lacks is said, its pieces then matched by their maps
  alone); with `--editor` they are read from the user's library and the user's imported maps are asked, as the fetch
  does. Without `--editor`, a map neither the game nor the workspace has is said as not asked of the editor, and the
  step that asks names the editor the map is tied to. It writes nothing, here or in the editor.
- A fetch whose project lacks something names `mapmaker needs <key>` after the steps that make it.
- A command of its own rather than an `inspect` flag: `inspect` lists the things a project holds, `needs` the maps it
  stands on, with steps of its own and an optional, read-only ask of the user's editor; as a command it shows in
  `mapmaker --help` beside `fetch`.
- The skill ([SKILL.md](../../tools/mapmaking/skill/SKILL.md),
  [published-projects.md](../../tools/mapmaking/skill/references/published-projects.md)), the workspace's starter
  instructions ([AGENTS.md](../../tools/mapmaking/templates/AGENTS.md)) and the editor contracts
  ([editor-contracts.md](../../research/editor-contracts.md)) name `needs --editor` among the commands that only read
  the user's editor.

Checked: [test_editor_reads.py](../../tools/mapmaking/tests/test_editor_reads.py): after a fetch that lists two
missing, one changed and one unavailable map, the fetch's next step names `mapmaker needs needs`; `needs --editor`
judges as the fetch did, says it is not settled and names the steps, then itself; without `--editor` the pasted
prefab the workspace lacks is said; nothing of the map folder or the user's stores is written; once the base's export
is in the cache it is present. On a project on a map the user imported, `needs` without `--editor` says the editor was
not asked and names `mapmaker needs on-import --editor <url>`; with it, the fetch-map step; once prepared, settled
with no next step. [test_skill_texts.py](../../tools/mapmaking/tests/test_skill_texts.py) holds the texts' lists of
editor commands to the parser's.

Agent use: `mapmaker --help` lists `needs`; a fetch's next step names it; `data.settled` says when the needs are met.

Known gaps: none known.
