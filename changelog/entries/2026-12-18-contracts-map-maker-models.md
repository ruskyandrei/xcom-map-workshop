### The contracts say what the map maker holds the editor to for placed models

[editor-contracts.md](../../research/editor-contracts.md) records the map maker's side of placed models (the asset
library plan, 22): section 23 (the workspace server's `serve --assets`, the build proof's `stale-assets` and the
compiles that capture the workspace's models, the records a generator writes, what a project needs of assets and the
refusal of `publish`, `put` and `prefab import`, the page's `viewer.modelMeshReady` that `drop` waits on) and a new
26.1a (the generator's and change list's model, the checks' box, roles and cover gap, `check size` and `asset show`).

Checked: `run_tests.py repo`; `run_tests.py mapmaking -k test_skill_texts` (which reads the contracts' list of the
commands that reach the user's editor).

Known gaps: none.

Agent use: none of its own; the contracts are what the map maker's commands and the skill are held to.
