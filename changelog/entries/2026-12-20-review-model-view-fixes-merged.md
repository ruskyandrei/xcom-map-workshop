### The review's model view and weight forecast defects are fixed and out of the known bugs

Stage R6's fixes are merged, and [Known bugs](../../KNOWN-BUGS.md) no longer lists KB-176 (editing one of two equally
named slots changed the wrong one), KB-187 (deleting, restoring or reimporting a model left its old mesh on the map),
KB-188 (placed models kept old durability and flag defaults after a save), KB-190 (reloading the browser discarded a
model edit), KB-193 (opening a model before a map had loaded left an empty view) and KB-194 (Build options omitted
materials and mispriced destroyed placements). Each fix has its own entry beside this one, with the tests that failed
before it.

**Checks.** On the merged tree: the `repo` and `node` suites and the viewer's asset, weight and material tests; the
browser runs follow with the whole check of the review's fixes. `mapmaker check size` reads a build's measured weight
and is unchanged; an agent names a slot by its `source` where two share a name, and the refusal says so.
