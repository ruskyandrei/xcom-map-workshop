### Measure built map sizes, editing delays, import and build work

[EXP-229](../../research/experiments/EXP-229-editor-performance.md) separates installed
package and ZIP bytes from lighting memory and local reports. It records block-by-block
compression trials, content changes on isolated full builds, repeated project opens,
selection and undo timings, and the path from importing a package to opening it.
It also measures a reduction in repeated native edit handling.

Added [F-1031 to F-1033](../../research/findings-register.md#toolchain) and
[KB-221 to KB-223](../../KNOWN-BUGS.md) for stale imported missions, a decoded image
cached under the wrong input and a bake that can publish despite failed receivers.
The checks used temporary projects, real offline builds, package read-back, isolated
browser probes, targeted viewer, editor, mapmaking, Node, bake and package tests, and
the repository checks. Game loading, appearance and save compatibility remain untested.

This is a review and experiment record. It changes no shipped behaviour or agent
discovery. The existing [size check](../../tools/mapmaking/weight_checks.py),
[preparation](../../tools/mapmaking/game_scene.py) and [build commands](../../tools/mapmaking/map_runs.py)
remain the entry points. Checked the installed command forms through the help for
`mapmaker check size`, `mapmaker prepare` and `mapmaker build`.
