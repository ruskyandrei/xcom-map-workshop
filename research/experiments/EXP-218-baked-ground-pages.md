# EXP-218 · A painted path across two baked textures

20 December 2026 · LWR 3.00.01 · [F-1010](../findings-register.md)

## Control and game check

Two 8 × 8 tile patches in the [PaintTrial package](EXP-217-tiled-ground-layers.md) use separate
512² colour pictures. Each gives the surface 496 × 496 texels, 62 per tile, and evaluates a further
eight on each side from the continuous field. The corners address 8/512 and 504/512 in UV0.
The pair starts at (−1632, 384), meeting at X −864. The lightmap rectangles are each 104 × 116.

Measure X and Y in tiles from the pair's low corner. Centre the path at
`Y = 4 + 1.25 sin(π(X − 8)/4)`. Mix in linear light with 4 × 4 samples per texel, using the teal
picture through a distance of 0.6 tile from that curve in Y, fading by smoothstep to sand at 1.3.
The sand repeats every three tiles. A two-by-one tile repeat uses rows 836–1023 of the teal
band picture. The two opaque sRGB DXT1 chains cost 174,776 bytes each. A shared flat normal and
constant packed map at 64² bring the total mip payload to 355,040 bytes.

In battle the winding teal band crossed the middle of both sand patches. At (−864, 768, 4),
yaw 300, the overhead view, the low view at pitch −36 and the more distant one at 3,000 units
showed no clear line down the join. The blue movement outline crossed part of the view. These
pictures establish that the pair draws. They cannot establish agreement of every mip. The first
package used the picture's PM_Dirt. It did not preserve the original grass response.

## Where independent compression fails

Read all ten levels directly from each compressed package texture, including padded 2² and 1²
blocks. At each level compare 496 bilinear samples in linear RGB with wrap addressing, along
`v = (8 + j + 0.5) / 512` for j from 0 through 495, at the adjoining U limits. Convert samples back
to sRGB and take absolute channel differences on a 0–255 scale.

| Level | Mean difference | Largest difference |
| ---: | ---: | ---: |
| 512, 256, 128 | 0 | 0 |
| 64 | 1.83 | 17.20 |
| 32 | 2.89 | 20.00 |
| 16 | 3.24 | 25.86 |
| 8 | 3.24 | 15.75 |
| 4 | 1.25 | 6.59 |
| 2 | 0.52 | 2.04 |
| 1 | 0 | 0 |

The shared strip is narrower than one compression block at 64. Repeating offline with borders
of 0, 8, 16 and 32 texels moved the first mismatch to 512, 64, 32 and 16 respectively. The
eight-texel case reproduced all 20 original mips byte for byte. Wider borders alone lose detail
without ensuring agreement at distance.

## A shared palette at the join

Keep 512 through 128 unchanged. At 64 and 32, fit one pair of RGB565 endpoints to the 32 texels
of each corresponding pair of boundary blocks. Start with the principal axis and run three
least-squares passes. Keep an index per texel. Below 32 the filter reaches around each page.
Average the last column of the first and first of the second in linear light, and likewise the
opposite pair. Match both boundary block columns. At 4 and below match the single padded blocks.

The second package, MatchedTrial (`c809343c92b6`, intro `ad5e35ebf1b2`), used PM_Grass.
After compressed readback all 496 pairs at each of ten levels agreed. Two encodes reproduced the
same payload. Only 55 of 43,694 blocks changed, with no increase in bytes. At 8² this changed
87.5% of texels, averaging 4.25 codes per channel with a maximum change of 41. At 2² every texel
changed. Matching the edge can change the rest of a small image.

In a second battle the band was continuous across the centre of MatchedTrial at yaw 300, pitch
−89, distance 1,450 and field of view 67 and again at pitch −65, distance 3,000 and field of view
68. These cameras show the result at two distances. The evidence for the coarsest levels comes
from package readback.

This establishes a horizontal pair at equal levels. A grid with four neighbours, a corner,
different sampling levels across a join, anisotropic filtering, holes, normals and materials
with different physical responses each need their own check. The shared palette couples pages,
so an edge edit also invalidates its neighbours.
