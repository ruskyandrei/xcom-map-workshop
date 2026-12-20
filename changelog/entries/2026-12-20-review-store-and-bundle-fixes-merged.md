### The review's asset store, bundle and offer defects are fixed and out of the known bugs

Stage R1's fixes are merged, and [Known bugs](../../KNOWN-BUGS.md) no longer lists KB-164 (Keep both left imported
models and looks on the old pictures), KB-165 (replacing one model changed a second in the incoming prefab), KB-177 (a
build after an interrupted save captured a recoverable asset as missing), KB-178 (Replace overwrote a different asset
from the one reviewed), KB-179 (a bundle with a missing slot material passed the preview and failed the import), KB-180
(Replace claimed no saved work used a material a prefab needs), KB-181 (concurrent saves made two models each other's
wreck), KB-182 (deleting an asset with a previous revision could fail after removing it) and KB-185 (an offered update
left obsolete source files in its new revision). Each fix has its own entry beside this one, with the tests that
failed before it.

Left and listed: KB-195, the Import window's count of placements in what is open misses a model used only as a wreck.

**Checks.** On the merged tree: the `repo` and `node` suites, the viewer's asset and bundle tests and the map maker's
bundle tests. An agent sees the same plan through `mapmaker asset import <bundle> --preview`, which now sends what it
reviewed (state, revision, digest, reuse) with the write.
