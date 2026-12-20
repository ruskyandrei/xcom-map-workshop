# EXP-217 · Changing the textures in a three-layer game material

20 December 2026 · LWR 3.00.01 · [F-1009](../findings-register.md)

Can a painted surface keep using the game's own tiled blend when an author supplies the pictures?
[EXP-199](EXP-199-materials-made-from-pictures-by-day.md) tested one picture material at a time.
This trial kept one compiled game blend and changed its inputs in a scratch build.

## Five strips

The independent daylight map PaintTrial had no copy of the rock plateau material, its parent or
its grass physical material. Staging from CLrgScout_DeepWoods brought 49 objects, reused four
and cut no references. The donor was XComLevelActor_1148. The original
`RockPlateaus.Materials.RockPlateaus_Ground` uses `ENV_ForestGround` with `Rock_DifNrm` off.
The Dirt parameter supplies the rock colour. The similarly named Rock parameter is unused.

Copy the staged 1,333-byte instance with a new network index and lighting GUID. Update both the
named colour binding and the matching compiled texture reference. Keep the switches, parent,
physical material and normal maps unchanged. The five tops used identical local geometry, both
UV channels and vertex colours. Each 384 × 576 top had 24 strips, with 96 top vertices and 112
vertices overall, 56 triangles and an 80 × 92 lightmap. There were no placement colour overrides.

For local Y in 0 to 576, use `R = clamp((Y − 144) / 96, 0, 1)` and
`G = clamp((Y − 336) / 96, 0, 1)`. Write BGRA bytes (254, rounded 255G, rounded 255R, 255).
UV0 was (X / 192, (Y + 72) / 192). The centres were at Y −96. Each of the last three
strips kept the preceding replacement and added one more.

| Centre X | Binding changed | Lower band RGB | Middle band RGB | Upper band RGB |
| ---: | --- | --- | --- | --- |
| −1824 | Original game material | 89, 94, 91 | 57, 65, 46 | 65, 67, 48 |
| −1344 | Unchanged copy | 89, 94, 91 | 57, 65, 46 | 65, 67, 48 |
| −864 | Dirt to dune sand | 176, 135, 77 | 57, 65, 46 | 65, 67, 48 |
| −384 | Grass to plaster with a teal band | 175, 135, 77 | 74, 104, 102 | 110, 117, 103 |
| 96 | Leaves to sandstone | 176, 135, 77 | 74, 104, 101 | 155, 124, 84 |

## What the game showed

The compressed map and intro SHA-256 prefixes were `6c189230e187` and `0445d07c4de3`.
Read back all five slots and the same PM_Grass reference. In a hidden battle with the default
squad and no aliens, lift fog, hide the interface and look at (−864, −96, 4) at yaw 300,
pitch −89, distance 1,600 and field of view 76. The original and copy both ran from grey rock
through grass into scattered leaves. The next three tops showed the successive changes and soft
transitions. All three chosen colours appeared together on the last one.

The table gives approximate screen means using the pictured corners and local X 37 to 347 in
steps of two. Local Y bands were 25–131, 283–301 and 447–519. Corresponding means on the
original and copy differed by under 0.2 per channel before rounding. These are appearance checks.
The changed middle picture also affects the upper band because the top layer has patterned alpha.
The sand showed the original rock relief. A colour change alone cannot transfer a surface's relief.

## Match the normals

In MatchedTrial, compare the original at X −1824, sand with the rock normal at −1344,
sand with its own DirectX normal at −864, then the triple with the old normals at −384 and
with both Dirt_Normal and Leaves_Normal replaced at 96. Use the same overhead camera. The
smaller X values appear to the right. The two new sand surfaces showed shallow dune ripples.
The other two retained deep angular rock shading. This was especially clear at (−1104, −310, 4),
yaw 300, pitch −54, distance 1,320, field of view 36. The third layer kept its sandstone pattern.
There is no independent Grass_Normal on this permutation. Count three colours and two normal
inputs. A recipe requiring three independent normals needs a different route.

## Physical response

A separate offline baked package bound the same page to dirt, masonry and grass, with grass
repeated. Adding the receiving physical material to the instance key gave three instances of
760 bytes, the two grass slots sharing one. They shared the same three textures and 24 mips
(180,264 bytes) across all four placements. Grass came with the donor. No component or body
override superseded the assignment. This used explicit bindings. Automatic discovery, footfalls
and impact sounds were not tested.

The result covers this exact permutation. [EXP-218](EXP-218-baked-ground-pages.md) tests the
alternative for incompatible inputs. A general instance writer, independent tiling transforms,
arbitrary normals, breakable pieces and plain EW remain outside this proof.
