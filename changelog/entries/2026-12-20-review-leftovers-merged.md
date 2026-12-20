### What the review's fix stages left is fixed, and three more entries leave the known bugs

Stage R7's fixes are merged, and [Known bugs](../../KNOWN-BUGS.md) no longer lists KB-203 (a saved look named Draft or
Applied could not be opened, renamed or deleted), KB-195 (Replace's note missed what is open that uses a model only as
its wreck) and KB-202 (the cutaway preview listed a placed model on another floor than the Build). With them: a
material deleted or restored from its card redraws what names it at once; a save of a model waits for the Bake
preview's looks in flight and holds the next until it has ended, so none is asked of the revision the save replaces
(F-971); a fold of the model's panel just opened stays open when an answer redraws the panel (F-972); the blank stage
test of the Bake preview writes each version at a time of its own; and a saved look's offer is checked end to end
naming the user's revision of its material. Each has its own entry beside this one, with the tests that failed before
it.

Left and listed: KB-207 (a material's Replace in the Import window says nothing of what it changes). Not covered: a
reimport could meet the same order of requests as F-971 (it needs a file pick and an upload first).

**Checks.** On the merged tree, every suite whole: `repo` (53), `node` (110 files), `viewer` (1463), `editor` (821),
`upk` (345), `release` (38), `mapmaking` (911, run with its ports free) and `bake` (1850). Every browser run of
`browser_smoke.py --all`: 24 of 25 passed with two test servers side by side; `material-view` timed out there before
its page had loaded, beside a baked Build and another suite, and passed three times of three run alone (and six of six
in the stage's own runs). The `controls` run, which had failed once under the same load on the tree before this merge,
passed.

**For agents.** Nothing new to call: the look routes, `mapmaker asset` and the offers behave as their help and the
skill already say; the fixed cases are held by `test_look_writes`, `test_offer_fidelity`, `model_wiring_test.mjs` and
`asset_bake_test.mjs`.
