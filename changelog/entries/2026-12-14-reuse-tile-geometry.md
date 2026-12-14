### Reuse collision geometry between consecutive tile passes

The [copy tool](../../tools/bake/native_copy.py) passes the geometry used for [diagonal cover](../../tools/bake/diagonal_keep.py)
to the [starting tile pass](../../tools/bake/start_tiles.py). A volume refit reloads geometry and a grid write
reads back the updated tile data. No data carries across builds.

Checked the [starting tile tests](../../tools/bake/tests/test_start_tiles.py) and verified that quick builds
on railway, quarry and outpost projects matched the preceding packages. No in-game check. Agents still use
the same build and verification commands. No interface or skill change.
