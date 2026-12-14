### Map maker: a user's own map changed across two sessions, tried with Codex and with Claude

The last stage of the review's fixes: each client was given only the folder of an installed trial release and asked,
in two separate sessions, first to make a map and then to change that map after it had been edited by hand. Both
passed. What they tripped on is fixed in the entries named below.

How each trial ran (a stand-in editor on a test port, with stores of its own, stood for the user's editor; nothing
of a real editor or its stores was read or written):

- **Session A, from the installed folder.** The agent found the installation's `AGENTS.md`, made a workspace with
  `mapmaker init`, read the skill, made a depot map with a generator, ran the quick and the baked build and their
  checks, took pictures, gave the recipe for opening the draft again, and stopped without saving anything to the
  editor. On the word, one `mapmaker publish` made the project in the stand-in editor.
- **Hand edits.** In the stand-in editor a prop was moved, a second mission added and the project's picture set, as
  a user would.
- **Session B, a new session in an empty folder.** The agent found the project with `mapmaker projects --editor`,
  fetched it, and changed it with change lists (`mapmaker inspect`, `mapmaker patch apply`): a gate for a fence
  section, lights, and in one trial a prefab pasted from the stand-in's library (`mapmaker prefab list --editor`,
  `prefab fetch`). It ran the checks on a quick and a baked build and stopped at the put's preview.
- **A save behind its back.** Another hand edit was saved before the word was given. The put stopped on the newer
  save; the agent fetched it again (`fetch --from-key`), carried its change over (`patch carry-edits`), rebuilt,
  checked and asked again. In one trial the cover check found that the hand edit had taken two corner leans away, and
  the agent reported it instead of moving the user's prop.
- **The final put**, compared field by field with the hand-edited save: only the changes asked for differ. The moved
  props, the added mission, the picture (its name and its bytes) and every other field are as the hand edits left
  them. No server of the agent's was left running.

| | Codex | Claude |
|---|---|---|
| Session A | about 20 minutes; build, cover, play and size checks pass on the quick and the baked build | about 39 minutes; floors, cover and routes pass; the saved project's check fails on floating parts of copied vehicles, left as found |
| Session B | about 10 minutes | about 26 minutes, with the pasted prefab |
| The put after a save in between | stopped, carried, asked again | stopped, carried, asked again |
| The final save | the asked changes only | the asked changes only |

Fixed from what the trials reported:

- a false `landing-outside` warning on a map whose grid starts a hair over its ground
  ([entry](2026-12-14-landing-zone-a-hair-under-the-grid.md), F-398);
- a change list could not add, size or delete a cover block or blocker, which a gate in a fence with a blocker
  behind it needs ([entry](2026-12-14-change-lists-cover-blocks.md));
- `mapmaker inspect --text` did not find a copied piece by what it copies, and `--target` gave one line
  ([entry](2026-12-14-inspect-finds-pieces-by-mesh.md), [entry](2026-12-14-inspect-target-whole.md));
- nothing said a fetched project's needs were settled short of fetching it again
  ([entry](2026-12-14-mapmaker-needs.md));
- unclear answers: how a prefab is pasted on a fetched map, a diff's lines for the project's own pieces, the
  overhead picture of a grid smaller than its base map's, where a building prefab stood
  ([entry](2026-12-14-map-maker-answers-reworded.md)); a route's climbs, drops and doors named by their tiles
  ([entry](2026-12-14-route-links-by-tile.md)); `new --replace` leaving the old project holding its map names
  ([entry](2026-12-14-new-replace-frees-map-names.md)).

Checked: the trial release was made with [make_release.py](../../tools/release/make_release.py) (no installer) and
passed [smoke_release.py](../../tools/release/smoke_release.py) in all steps but the one that needs Setup.exe. After
the fixes: the `mapmaking` suite (652 tests, the five that need the game's install passed over), `repo` and `release`
pass on the branch, with the landing tests of `editor`; the install's own test of a fence gate, lights, a prefab and
pods changed on a real map by a change list passed where the fixes were built.

Known gaps: the trial maps were not loaded in the game. The trials ran before the fixes above, so the fixed answers
were checked by their tests, not by a third session. The installer was not built for the trial release.

Agent use: this entry is the check that an agent reaches the whole flow from an installed folder alone: the
installation's `AGENTS.md`, `mapmaker init`, the workspace's skill, then `mapmaker projects --editor`, `fetch`,
`inspect`, `patch apply`, `review`, `put` and `recover`. The flow is the skill's "Working on a map the user already
has" and the workspace's `examples/depot-gate`.
