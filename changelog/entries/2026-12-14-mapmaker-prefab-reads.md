### Map maker: the user's prefab library listed and a prefab of it copied into the workspace, read only

An agent can now see the user's prefab library and use one of its prefabs in a workspace's maps, reading the user's
editor and nothing else.

- [editor_reads.py](../../tools/mapmaking/editor_reads.py) (a new family): `mapmaker prefab list --editor [<url>]`
  lists the user's library (id, exact name, revision, tiles, whether a preview is kept, whether a page keeps unsaved
  changes, how many prefabs share the name in any case, what the workspace holds of it) and a file the editor can't
  read apart, by its file name. `mapmaker prefab fetch <id or exact name> --editor [<url>]` reads the prefab and its
  preview twice (a save in between stops it), holds it to the editor's own prefab checks, and copies it into the
  workspace's library exactly as the editor sent it (its id, name, revision and schema), the preview where the store
  keeps one, read back through the store; `.mapmaker/fetched-prefabs/<id>/` keeps the bytes, the preview and a record
  (revision, SHA-256, the editor and its library folder, the local file). It stops, writing nothing, on a prefab of
  that id in the workspace that is not an unchanged earlier fetch of it (`id-taken`), on another prefab of its name in
  any case (`name-taken`), and on an earlier fetch the user has saved again since (`fetched-before`, its next step
  `prefab delete` and a new fetch; the earlier fetch's files are kept under its revision). Fetched again unchanged, it
  writes nothing. Its answer lists the maps the prefab's pieces come from, matched by SHA-256 against the workspace.
- [project_needs.py](../../tools/mapmaking/project_needs.py) (new, pure): what a project or prefab needs (its base map,
  the maps its records take pieces from, the hashes its prefabs name) and each need judged against what was observed:
  present, missing with the step that makes it, changed (another file: a changed base map or donor, with a step only
  where one makes the wanted file) or unavailable (never taken for an empty map).
- [page_steps.py](../../tools/mapmaking/page_steps.py): `prefab list` takes `--editor` and hands it to editor_reads; its
  help and `prefab import`'s ([project_patch.py](../../tools/mapmaking/project_patch.py)) say which way each goes.
- Texts: the [skill](../../tools/mapmaking/skill/SKILL.md) and the workspace's
  [AGENTS.md](../../tools/mapmaking/templates/AGENTS.md) list the commands that talk to the user's editor and those of
  them that only read; [published-projects.md](../../tools/mapmaking/skill/references/published-projects.md),
  [prefabs.md](../../tools/mapmaking/skill/references/prefabs.md), [editor contracts](../../research/editor-contracts.md)
  section 23 and [ARCHITECTURE.md](../../ARCHITECTURE.md) (the module's place).

Checked: [test_editor_reads.py](../../tools/mapmaking/tests/test_editor_reads.py) on two real editor servers (a
workspace's and one standing for the user's, on one made-up game): the list with two prefabs of one name in two cases,
a draft, a prefab without a preview and an unreadable file, the user's stores (projects, prefabs, imported maps: every
file's name and bytes) unchanged; a fetch copying the prefab as sent with its preview and record, the workspace's
server listing it, a fetch again writing nothing, a save by the user stopping the next fetch, then delete and fetch
again keeping the earlier record; a prefab of the same id made in the workspace and one of its name in another case
each stopping it with the workspace's files unchanged; a fetch by exact name, refused for two of one name; on a
workspace with an empty cache, a donor the game has (missing, `mapmaker prepare`), a changed donor (the game's file
another than the one the prefab names) and one the game lacks (unavailable), then present and changed again as the
workspace's piece library reads one file or another; and a generator whose `ctx.paste` names the fetched prefab,
pasted by a stand-in page that finds it as the page's paste does on the workspace's real server, the saved project
holding its two pieces at the paste's place and its group. [test_project_needs.py](../../tools/mapmaking/tests/test_project_needs.py)
holds the decisions, and [test_skill_texts.py](../../tools/mapmaking/tests/test_skill_texts.py) holds the skill, the
workspace's instructions and the contracts to the parser's commands that take `--editor` (and of them those with no
`--apply`). The mapmaking and repo suites passed.

Agent use: `mapmaker prefab --help` lists `fetch` beside `list` and `import`, each saying its direction;
`mapmaker prefab list --editor` ends with the fetch line, and a fetch's next step is the generator's `ctx.paste`
line. The skill names both commands where it lists what reaches the user's editor, and published-projects.md says the
way; the test runs them through `mapmaker.main` as an agent does.

Known gaps: a prefab is pasted again by the page alone; a patch that pastes a fetched prefab waits for `patch apply`.
A list asks the editor for each prefab's drafts in a request of its own.
