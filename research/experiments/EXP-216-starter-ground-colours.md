# EXP-216 · A road across the New map ground

20 December 2026 · LWR 3.00.01 · [F-1007 and F-1008](../findings-register.md)

## Change one thing at a time

Use the existing New map source. A is the unchanged layout, B the same actors with a new top
material and uniform grass, C the same as B with the track in each component's colour array.
There are no added actors in this comparison. Each stock `CFloor_864` has four top vertices and
a slot 0 material override for Grass_GreenYellow. Changing a mesh's default material alone would
leave that override in force.

In a scratch copy after grid preparation and lightmap separation, stage the GroundForest dirt
material used in [EXP-215](EXP-215-native-ground-track.md). Preserve the stock mesh. For each
component write a private mesh with ten original non-top triangles in slot 0 and 36 × 36 quads
at 24-unit spacing on the top, in a new slot. Keep Z 2, original bounds, collision tree and body.
The mesh has 1,389 vertices. Apply a full per-placement BGRA override, including unchanged sides.
Give the top a common mapping `((worldY + 480) / 192, (480 − worldX) / 192)`. Each 864-unit block
covers four and a half repeats. Resetting UV0 on every block would shift the pattern.

On the larger layout the road follows `X = 480 + 345 sin(π(Y + 480) / 864)`. Add a spur along
Y 384 extending 700 units either side of X 480. Use the smaller of the distance in X to the
road and distance to the finite spur. Red is 0 through 66, fades by smoothstep to 255 by 120,
and stays 255 elsewhere. Green, blue and alpha stay zero on top. For the small map shift the
road 864 units toward negative X and restrict edits to the playable area.

## Package checks

Compare three outputs in each of eight cases. Test both starter recipe versions at 45 × 54,
then a version 2 partial edge and its growth by 13 blocks. Run each with Quick and baked Build
settings. [Tactical grid](../../tools/shapes/tactical_grid.py) reach counts are from deployment.

| Tiles and levels | Blocks | Shared positions | Red bytes changed | Stored links / stops reached | Predicted links / stops reached |
| --- | ---: | ---: | ---: | ---: | ---: |
| 45 × 54 × 12 | 30 | 1,753 | 2,820 | 18,556 / 2,412 | 18,850 / 2,430 |
| 26 × 34 × 8 | 12 | 611 | 1,956 | 6,422 / 866 | 6,716 / 884 |
| 37 × 41 × 8 | 25 | 1,432 | 2,274 | 11,378 / 1,499 | 11,672 / 1,517 |

In each case the actor list, floor owners, world data container, cover and traversal matched A.
The stored graph already missed 18 destinations in A. Predicted traversal reached every stop.
Requiring two-way walking links from the soldier starts in A and the corrected C2 below
gave 2,412 of 2,430 in both. The 18 had no outgoing links, including (16, 12, 0) and (16, 13, 0).
This repeats the bare control in F-872. [New-floor linking](../../tools/bake/start_tiles.py)
fills planned floors with empty lists, leaving untouched original records as they were.
See [KB-209](../../KNOWN-BUGS.md). The comparison measures the stored graph before battle,
without establishing any in-battle obstruction.

All shared positions matched in UV0 phase and colour. On the 45 × 54 version 2 baked control,
A/B/C were 5,915,324 / 6,959,217 / 6,963,128 bytes. The B to C change touched twelve components.
All 30 re-exported paint buffers matched the native colours after channel conversion. A second
trial inserted the redirects before [Build.light](../../tools/editor/build.py) and retained the
30 overrides and tactical results through both build modes. This bypassed document parsing.

## Battle and lightmap edge

The first battle on TestStarter2 (`fafa6c399c26`) showed the winding track and crossroad through
the joins. A soldier went from (240, −336) to (623, −625), crossing both block boundaries.
The log reported four tiles, final Z 67 and no cover. A straight dark line ran across grass and
dirt. It disappeared in the same view with lighting disabled. The unmodified starter ground between
the strips in [EXP-217](EXP-217-tiled-ground-layers.md) also shows dark joins.

The top chart reaches a lightmap boundary. In both A and C, bilinear sampling at X 480, Y 64 and
−930 returned channel means of 169.20 / 161.55 in the two lighting textures on one side and
248.22 / 237.00 on the other, in 0–255 units. In a second package C2 (`a19bb582e9da`), inset
the top UV1 interval by 2/62 at each end on each axis. Only the 30 meshes' top lightmap coordinates
changed. Both sides then gave 248.22 / 237.00. Six sampled joins agreed.

The line disappeared in battle. Compare the views centred at (480, 384, 2), yaw 210, pitch −55,
distance 1,300, field of view 39. Across X 100–1179 on the picture, take the five rows around
`round(362 + (X − 640) / 6)`. Mean RGB rose from 51.98 to 65.31. Rows 11 to 20 pixels away
on either side averaged 66.43 in both. Apply the chart adjustment before relighting. On an
already shadowed map moving UV1 alone could move a shadow.

## A single caster after the correction

TP216Caster (`19c904610229`, intro `d4918e4f1306`) placed one dumpster at (528, 336, 2)
over the four-block junction at (480, 384). Apply the inset and redirect before relighting.
Five components were relit, including the four adjoining planes. The corresponding world data
matched a build with the same caster on unpainted ground. In the close view the prop faded
to an outline, leaving one dark footprint. Overhead the prop was solid, with no repeated
shadow on neighbouring blocks. Compared with the matching C2 overview, 5,282 of 5,513 pixels
whose largest channel change exceeded 16 lay inside the 140 × 160 crop at (720, 295).

This test preserved the original floor actor, collision and lightmap assignment per component.
It did not test detach, clipboard, undo, arbitrary scales or shadow migration in existing maps.
The stock edge problem is [KB-208](../../KNOWN-BUGS.md). The scratch correction is confined to
the trial packages.
