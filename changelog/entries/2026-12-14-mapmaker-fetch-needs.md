### Map maker: a fetch says what the saved project needs of the maps it is made of

A project fetched from the user's editor now comes with the list of the maps it needs and what this workspace holds of
each, so an agent prepares what is missing before it compiles, and reports what no step here can give.

- [editor_reads.py](../../tools/mapmaking/editor_reads.py): `needs_after_fetch` and `pasted_prefabs`. The needs are
  the project's base map (its `source`), every map its records take pieces from (a copy's `from`, a lane's `donor`,
  its sun's dome), and the hashes the prefabs it pasted name (its groups' `prefab` labels, each read from the user's
  library; one the library no longer has is said, `prefab-gone`). Each is matched by SHA-256 against the workspace:
  the base map's export in its cache and a donor in its piece library, beside the game's file (or the workspace's
  imported map) a build reads. The answer's `data.needs` gives each row's state (present, missing, changed,
  unavailable), what the workspace holds, why, the step that makes it and what can't run without it, a finding each,
  the counts in the summary; the next step lists the steps that make what is missing first. What can't be worked out
  is said (`needs-unknown`) and none of it is taken as present.
- [project_needs.py](../../tools/mapmaking/project_needs.py): a map is present only when what the workspace read of it
  and the file a build reads are both the file named (an export kept from before the game's file changed compiles,
  and a build would read another file: changed).
- [project_patch.py](../../tools/mapmaking/project_patch.py): fetch, at each of its ends (fetched, baseline current,
  copy changed), asks editor_reads for the needs; its help says so.
- Texts: [published-projects.md](../../tools/mapmaking/skill/references/published-projects.md), the
  [skill](../../tools/mapmaking/skill/SKILL.md), [editor contracts](../../research/editor-contracts.md) section 23.

Checked: [test_editor_reads.py](../../tools/mapmaking/tests/test_editor_reads.py) on two real editor servers: a project
of the user's on a base map of the made-up game, with pieces from a donor the game has, a donor whose pasted prefab
names another file than the game's (a changed donor) and a donor the game lacks, fetched into a workspace with an
empty cache: base and donor missing with `mapmaker prepare <base>` and `mapmaker prepare` first in the next step, the
changed donor named as such, the last unavailable, the user's stores unchanged; the base's export written into the
cache, present on a fetch by key; the game's base file changed since, changed; the prefab gone from the user's library,
`prefab-gone` and its donor matched by the game's file alone. The pure rule in
[test_project_needs.py](../../tools/mapmaking/tests/test_project_needs.py). The mapmaking and repo suites passed.

Agent use: `mapmaker fetch --help` says what the answer lists; every fetch answer carries `data.needs` and puts the
steps that make what is missing first in its next step; published-projects.md and the skill's section on a map the
user already has say to make them before changing the copy.

Known gaps: a made shape's skin or a made wall's look naming another map's material is not counted among the donors.
An imported map is read from the user's editor in the next change; until it, a map the game lacks is unavailable.
