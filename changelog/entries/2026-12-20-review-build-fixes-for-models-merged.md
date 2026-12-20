### The review's Build defects for placed models are fixed and out of the known bugs

Stage R4's fixes are merged, and [Known bugs](../../KNOWN-BUGS.md) no longer lists KB-170 (a model stayed visible when
its building's floor hid), KB-171 (a model failed to build when only its wreck needed a cutout material) and KB-172 (a
raised model platform lost its cursor floors in the Build). Each fix has its own entry beside this one, with the tests
that failed before it.

Left and listed: KB-201 (a made shape can still be listed with a floor by its donor's saved listing or box) and KB-202
(the page's cutaway preview follows the record's hint in an edited building).

**Checks.** On the merged tree: the `repo` suite, the bake tests for model floors, wreck bases and made cursors, the
compiler's model tests and the map maker's cutaway and skill text tests. Not seen in the game: that a listed model
hides with its floor and that the cursor stops on a model deck's top. An agent asks for the tick with
`Doc.model(..., hides=True)`, as the skill's models page says.
