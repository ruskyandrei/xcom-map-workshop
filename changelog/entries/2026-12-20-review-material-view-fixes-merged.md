### The review's material view defects are fixed and out of the known bugs

Stage R5's fixes are merged, and [Known bugs](../../KNOWN-BUGS.md) no longer lists KB-168 (a replaced material picture
kept the old file), KB-189 (Ctrl+S skipped a name being typed), KB-191 (a rejected batch of pictures blocked uploads)
and KB-192 (materials named Draft or Reading could not be edited or deleted). Each fix has its own entry beside this
one, with the test that failed before it.

Left and listed: KB-203, a saved look named Draft or Applied cannot be read, edited or deleted (the same fault in the
looks' routes).

**Checks.** On the merged tree: the `repo` and `node` suites and the viewer's material and asset tests. Agents meet the
fixes through the same routes the page uses; no `mapmaker` command changed.
