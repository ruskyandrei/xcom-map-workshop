### Build independent generated shapes concurrently

[The build](../../tools/editor/build.py) can [prepare uncached shapes](../../tools/editor/build_shapes.py) in a
bounded worker pool. The [compiler](../../tools/editor/made_edits.py) still checks records in project order,
using the same [size measurement](../../tools/bake/made_shell.py) for the limits and field checks. [Mesh assembly](../../tools/bake/frac_walls.py)
groups identical shells per template, creates large batches on workers and assigns every export in order.
The [shape store](../../tools/bake/made_store.py) takes sizes from the directory listing and falls back to
temporary storage inside one build when shared writes fail. [Test runner help](../../tools/run_tests.py) lists the folder variable. Its digest changes once with the source.

Checked 132 selected bake and 198 editor tests, including [cold preparation](../../tools/editor/tests/test_compiler_generated.py),
[shared meshes](../../tools/bake/tests/test_frac_walls.py) and [read-only storage](../../tools/bake/tests/test_made_store.py).
Compared first and repeated Quick builds of an outpost and an outpost variant with temporary storage. Each map
and intro matched the original. No game test. This uses the existing `mapmaker build` and `mapmaker check build`
interfaces, with no new options or discovery steps.
