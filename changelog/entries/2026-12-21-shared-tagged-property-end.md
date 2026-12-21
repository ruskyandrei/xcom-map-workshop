### Read the end of tagged properties in one place

[Generated walls](../../tools/bake/frac_walls.py), [model wrecks](../../tools/bake/model_breaks.py)
and [sun shadows](../../tools/bake/sun_bake.py) now use
[`native_copy.props_end`](../../tools/bake/native_copy.py). The move check matched the
previous reader and all five callers after substituting the helper name and local imports.

A [synthetic component](../../tools/bake/tests/test_frac_walls.py) checks names added
during the build, edits before the closing tag, the untouched native payload and a missing
terminator. All 20 selected bake checks passed, including broken walls, model swaps and
[shadow maps written after turning the sun](../../tools/bake/tests/test_sun_bake.py).
This shares an internal reader on the existing `mapmaker build` path. No agent command
or discovery change. No game run.
