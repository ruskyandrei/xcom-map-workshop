### Keep the playable area aligned with the grid after resizing a New map

In 0.11.0, changing a starter's grid could leave reachable tiles that rejected moves
or killed units entering them. The [build](../../tools/bake/shell.py) applied a relative
resize as the absolute scale of an already scaled level volume. It now fits the original
brush to the requested world bounds and keeps the height when only the footprint changes.
Rebuild the existing project to update the map. Its starter and placed pieces stay intact.

On a reported 54 × 54 starter resized to 74 × 38 × 7, the level volume covered only
49⅓ × 25⅓ tiles. A Quick Build now matches all three grid dimensions. Regenerating the
starter from scratch also matched the saved package hash. The [resize tests](../../tools/bake/tests/test_shell.py)
cover growing, shrinking, retaining a scaled height and returning to stock dimensions.

Agents can follow the [resize instructions](../../tools/mapmaking/skill/references/base-map.md#resize-and-change-missions)
and run `mapmaker build <key> --quick`. The [workspace test](../../tools/mapmaking/tests/test_blank_workspace.py)
checks the finished package's level volume against its tile data after resizing a generated
variant. No in-game playtest.
