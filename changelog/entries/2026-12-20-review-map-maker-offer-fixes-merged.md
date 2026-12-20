### The review's map maker offer and workspace geometry defects are fixed and out of the known bugs

Stage R2's fixes are merged, and [Known bugs](../../KNOWN-BUGS.md) no longer lists KB-166 (an asset proposal showed zero
changes while changing how a model breaks), KB-167 (a check overlapping a save cached the wrong model size), KB-183 (a
lost reply discarded the recovery information of a completed offer), KB-184 (an offered model was refused after its
dependencies had been transferred) and KB-186 (checking a project's needs stopped on a newer picture material). Each fix
has its own entry beside this one, with the tests that failed before it.

With this merge all 32 defects of the branch review (KB-163 to KB-194) are fixed and out of the list. Found on the way
and listed: KB-195, KB-201, KB-202 and KB-203.

**Checks.** On the merged tree: the `repo` suite and the map maker's offer, asset, needs, placed model and skill text
tests; the whole suites and browser runs follow on this tree. New for agents, all in the skill's pages and the
commands' help: `mapmaker asset fetch <id> --editor --type material`, the outcome `not-read-back` with
`mapmaker asset recover`, and the notes `reference-as-theirs` and `reference-as-ours`.
