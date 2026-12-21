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

## Battle checks, 21 December 2026

Played four fresh battles in the LWR v3 lab copy. Each used the same independent
map without extending the road or moving the slab. Compared the first turn's
saved floor, cover and cover location records over the same rectangle. Each had
251 floor tiles. Count a tile as covered when any of its four direction bits is set.

| Build | Covered tiles | Low cover positions at the block | Interior walking Z |
| --- | ---: | ---: | ---: |
| Original quick build | 57 | 2 | 35.5 |
| Explicit simple line collision on both slab parts | 100 | 8 | 33.5 |
| Additional collision triangles inside the slab at 29.5 | 100 | 8 | 35.5 |
| Final quick build with line collision up to the visible top | 100 | 8 | 35.5 |

The original game gave both sides a floor at 35.5. The six positions without
pavement had no cover. Changing just the line flag restored them but put the
soldier on the inset collision top. The extra triangles worked at the cost of
another set of faces and a second cover height. The final build uses the existing
solids with their tops at the drawn surface. All 57 original covered tiles kept
their cover words and 43 more gained cover. The cover positions are at Z 31.
The original and final walking heights agree to 0.001 unit across the room.

The eight positions were X 25 and 28 at Y 20 and 21, and X 26 and 27 at Y 19
and 22, all on level zero. The [cover audit](../../tools/mapmaking/cover_checks.py)
and final battle agreed on low cover at all eight. A soldier walked nine tiles to
(25, 20, 0). The game reported the soldier in cover, value 30 and flags
`0x888`, matching the saved position.

The [writer](../../tools/bake/frac_walls.py) selects a distinct mesh for the raised
placement so a lower copy of the same floor keeps its original collision. It keeps
the footprint and authored holes. Slabs with missing fragments and slabs that can
break still need fragment checks. Tilted surfaces, thin slabs entirely above the
probe and tops reaching the small occupancy box are outside this fix.

## Separate occupancy difference

Tile (19, 25, 0) accounts for the 99 versus 100 covered tiles after the fix.
In every build the stored flags were `0x429fff` with no cover. The only piece
meeting the small occupancy check in the final build was a made wall on a
decorative fractured actor. All four battle saves had `0x43bffe` and cover
`0x0f` there. This is [F-1021](../findings-register.md#tiles-cover-and-placement),
independent of the six recovered positions. No soldier tried to stop on that tile.
