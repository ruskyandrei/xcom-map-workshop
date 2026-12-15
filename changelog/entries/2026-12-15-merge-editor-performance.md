### Merge the editor performance improvements

Merged the editor performance branch into main. Removed KB-98, KB-99 and KB-100 from the
[known bugs](../../KNOWN-BUGS.md) and marked F-408 through F-410 fixed in the
[findings register](../../research/findings-register.md). The editor releases discarded drawing
resources, shares compressed texture reads and skips redundant work during selection and idle
frames. View options includes a 1× drawing limit. KB-101 remains open.

The merged tools match the branch tested in [EXP-165](../../research/experiments/EXP-165-editor-performance-checks.md).
The staged editor passed inspection, picture and prefab checks. The [installed skill](../../tools/mapmaking/skill/SKILL.md)
explains how to read the drawing scale from `mapmaker shots`. The merge added no new command.
Checked the merge diff and ran the repository suite. No game launch.
