### Keep the lighting edit once in a local report

[Relight](../../tools/bake/relight.py) emits report version 2, with the shared edit at the
root. Workers no longer send that large value back for each receiver, and cached receivers
cannot bring an old edit along. The [profile reader](../../tools/bake/profile_build.py)
supports earlier reports and makes the shared value available under each delta in memory.

Checked the [reader](../../tools/bake/tests/test_build_timing.py), [light output](../../tools/bake/tests/test_relight.py)
and [changed texels](../../tools/bake/tests/test_faster_bake.py), plus repository rules. This
affects local diagnostics only. Installed map bytes, commands and agent discovery are unchanged.
External readers of raw reports should use the root edit with version 2.
