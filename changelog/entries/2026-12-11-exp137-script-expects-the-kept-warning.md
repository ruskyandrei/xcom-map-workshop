### EXP-137's script expects the compile's new warning on its URB_Bar project

[exp137_project.py](../../tools/editor/examples/exp137_project.py)'s project a deletes one of the two blocks
`patch_bar`'s dumpster change names, the case the compile's warning `patch-needs-kept` was then written for (F-376),
so a rerun counted that warning as unexpected and reported the compile as failed. The project's expected warnings
now name it.

**Checked:** the script run again with `--compile --only a` from the lab copy: one warning, none unexpected, every
check passed; the `repo` suite.
