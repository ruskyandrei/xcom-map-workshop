### Map maker: fetch takes the project a map is tied to, and the editor's projects are listed by id (KB-82)

Fetching the user's project now says which project it means: a map of the workspace by its key and the editor it is
tied to, any other by its id or exact name, with a read-only list of the editor's projects to find the id.

- [project_patch.py](../../tools/mapmaking/project_patch.py): `mapmaker fetch --from-key <key> --editor [<url>]`
  (in place of the project, never with `--key`) takes the project id and the editor's store from the map's own
  records (its baseline's `record.json`, a transfer under way, or an older map maker's publishing record), refuses an
  editor whose projects folder or game is another (`other-editor`, its next step naming the address the map is tied
  to), never looks a project up by name (a tied id the editor no longer has is `no-project`, the copy left as it is)
  and never takes another key. `fetch <project> --editor` stays an id or an exact name; a word that is the key of a
  map here tied to another project is refused (`key-not-name`) rather than read as the other project's name, and a
  key made from a name that is taken is said (`new-key`). New `mapmaker projects --editor [<url>]` lists each
  project's id, exact name, base map, revision, whether a page keeps unsaved changes, how many share its name and the
  key of the map here tied to it, and lists a file the editor can't read apart, by its file name; a fetch of an id
  the editor lacks says how many of its files can't be read. Every next step that fetches a map's own project again
  says `fetch --from-key <key>` with the editor the command used, and a patch's next step names the editor the map
  is tied to.
- Texts: the [skill](../../tools/mapmaking/skill/SKILL.md),
  [published-projects.md](../../tools/mapmaking/skill/references/published-projects.md), the workspace's
  [AGENTS.md](../../tools/mapmaking/templates/AGENTS.md), [editor contracts](../../research/editor-contracts.md)
  section 23 and the commands' help.
- [KNOWN-BUGS.md](../../KNOWN-BUGS.md): KB-82 taken out.

What failed before: with the fetch as it was, `mapmaker fetch <key> --editor` (the skill's line) on a map whose key a
user's project was named after fetched that other project into a new folder `<key>-2`; `projects` and `--from-key`
did not exist, and recovery and conflict answers advised a fetch by id.

Checked: [test_fetch_selection.py](../../tools/mapmaking/tests/test_fetch_selection.py) runs the fetch lines the
skill's page shows, placeholders filled, on two stand-in editors (two real editor servers with stores of their own):
two projects of one name (refused by name, listed with both ids, fetched by id, then by key), a key that is another
project's name (the old line refused with no new folder, then the tied project fetched by key), a renamed project
(still fetched by its key, the new name taken in), a tied project that is gone with another of its name made (nothing
fetched, the copy as it was), a key tied to one editor asked of the other, which holds a copy of the same file
(refused, the next step naming the tied editor), a key never tied, an unreadable file listed apart, and next steps
naming the editor given. [test_transfer_recovery.py](../../tools/mapmaking/tests/test_transfer_recovery.py) follows
the recovery answers' `fetch --from-key` lines. The mapmaking and repo suites passed.

Agent use: `mapmaker --help` lists `projects`; `mapmaker fetch --help` gives both ways to name the project. The
skill's [published-projects.md](../../tools/mapmaking/skill/references/published-projects.md) shows the sequence, and
the test runs those very lines.

Known gaps: `projects` lists every project the editor has, without a filter.
