# EXP-226 · Interior cover on a raised fractured floor

20 December 2026 · LWR · [F-1020](../findings-register.md#tiles-cover-and-placement) · KB-211

## Observation

A Workshop 0.11.1 report described walkable ground with cover at the paved edges
and missing cover inside. Extending the road under the room reportedly restored it.
The saved project and build snapshot agree. The road stops outside the room.
An offline quick build on the matching base reproduced the reported build counts,
including 744 tiles gaining cover across the map. The archive has no battle tile dump.

## Two floor checks

The [walking check and cover step 6](../native/cover-build.md) start at different
heights. On this level, walking looks from about 61 down to −3. The cover check
looks down 36 from about 31 at a point 40 units back from the obstacle face.
The slab has no holes. Its two parts meet at the same height. The drawn top is
35.5 and its convex collision runs from −21.69 to 33.5. The entire cover line
is inside the solid and below the visible top.

[Workshop](../../tools/bake/tile_world.py) assumes simple line collision when the
mesh omits the switch. Its convex check gives an immediate hit inside the solid.
An upward-facing triangle above the start of a downward line gives no hit.
The distinction matters for the [cover rule](../../tools/bake/tile_rule.py).

Checked the original floor in `URB_SlaughterhouseA`, `XComFracLevelActor_28`,
against its own geometry. All 95 stored floor records, including 89 with the floor
flag still set, and all 71 stored cover points have Z 258. At those points lines
against the triangles give 258 and lines against the simple solids give 256.
This supports testing the surface on this floor. It does not establish the line
choice for every fractured piece or for a battle rebuild.

## Controlled comparison

Read the rebuilt package with [Loaded](../../tools/bake/diagonal_keep.py).
For the 22 × 14 tile centres within the ground slab, rerun occupancy, floor,
standing room and straight cover. For the surface trials use the two generated
meshes' triangles for engine line checks on that slab alone. Keep the box sweeps
on their original kind of collision. Vary the support under the room or the slab
height in memory, leaving the obstacles in place.

| Trial | Walkable floor candidates | Tiles with cover | Low cover positions around one interior block |
| --- | ---: | ---: | ---: |
| Workshop rules as shipped for these traces | 248 | 99 | 8 |
| Slab surface | 248 | 50 | 2 |
| Slab surface and road extended beneath it at 17.1074 | 248 | 99 | 8 |
| Slab surface lowered to 30 without extending the road | 248 | 99 | 8 |

The 49 lost tiles stood directly on the slab. The two surviving positions at the
block had pavement under the cover point. For example, on tile (25, 20, 0) the
line at (357.64, 623) misses the floor. Across the same block on (28, 20, 0)
the line at (610.57, 623) also meets pavement. The road trial gives the first
line a hit below the slab while the soldier still walks on the slab.

## Remaining check

Compare those two positions in battle on the original, then with only the road
extended, then with only the slab lowered. Check floor and cover heights after
the battle rebuild. Lowering the slab can expose the higher pavement at the edges.
The tested Z 30 applies to this level and grid. A saved cover audit alone cannot
confirm the result in battle.
