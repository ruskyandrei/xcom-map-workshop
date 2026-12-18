### A store's write conditions are checked by one function

The comparison of a tool's conditional write (`require`: the revision, the kept picture, no drafts) against what a
store found as it writes moved out of `ProjectStore.require` into a function of its own,
[projects.py](../../tools/viewer/projects.py) `unmet(noun, wanted, found)`, so the asset store can end its own
`require` there too rather than copy it. The project and prefab stores work out what they find as before and give
the same answers, words and 409s.

- Checked with the viewer and mapmaking suites' store, prefab, transfer and patch tests (`-k test_projects -k
  test_prefabs -k test_prefab_transfers -k test_project_patch`, and `-k require -k conditions`): unchanged.
- Agent use: none changes; `publish`, `put` and `prefab import` send the same conditions and read the same answers.
