# EXP-214 · Sampling a winding band on a made ground patch

20 December 2026 · Offline, in memory, on `0fd4e0d1` · [F-1005](../findings-register.md)

Can the existing mesh and preview writers carry a local change of vertex red across an otherwise
flat top? Compare the same field on the ordinary patch and on two finer triangulations.

## Control

Two entries in the [ground catalogue](../../tools/bake/looks/ground.json) share the name Ground
Forest Dirt and the mesh `grassPlanes.grassPlaneFlat`. Resolve the look by mesh, full material path
and the catalogue's measure version with [looks.resolve](../../tools/bake/looks.py). Use
`GroundForest.Materials.GroundForest_Dirt`. Its outside BGRA is `0000ff00`. The EarthElevation
entry has `0721ed00` and gives a different lightmap rectangle.

1. Use [ground.build](../../tools/bake/ground.py) with the default template, free patch, seed 1,
   X and Y each 0 to 768, Z −8 to 0. Keep the four sides. Take the first polygon of `faces_of`
   as the top. Leave it whole, then separately run [roughen](../../tools/bake/made_shell_rough.py)
   on that top alone with flat shading, seed 1 and one zero-depth layer of grain 96 or 48.
2. At each top corner set `t = min(1, abs(y − 384 − 96 sin(2πx/768)) / 96)`. Set BGRA to
   `(0, 0, round(255 × t² × (3 − 2t)), 0)` using Python rounding. This vertical distance to a sine
   curve defines the test field. It makes the same sample easy to reproduce on all three meshes.
3. Pass those polygons and the unchanged sides through [assemble](../../tools/bake/made_mesh.py)
   with the patch's charts, recipe and one record. Compare every colour with
   [gen_mesh.write and read_native](../../tools/bake/gen_mesh.py). Also pass the same result through
   [viewer_mesh](../../tools/viewer/generated.py) and [glb_bytes](../../tools/viewer/mesh.py).
   Read `COLOR_0` from the GLB, round its normalized RGBA components back to bytes and reorder to BGRA.

## Readback

| Top | Unique top positions | Whole mesh vertices | Triangles | Distinct red bytes | Native mesh bytes | GLB bytes |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| Original | 4 | 20 | 10 | 1 | 1,101 | 2,908 |
| Grain 96 | 545 | 3,088 | 1,032 | 32 | 115,109 | 236,112 |
| Grain 48 | 2,113 | 12,304 | 4,104 | 98 | 457,637 | 936,540 |

All four original corners sampled red 255, so interpolation across the original top loses the
entire band. Both writers preserved every supplied colour at all three densities. The 16 side
vertices retained their original colours, the mesh bounds matched, and the five charts still fit
the same 104 × 116 rectangle. The refined top uses three separate vertices per triangle.

The byte counts cover the individual encoded meshes before package compression. The test used
no component overrides or game package. It leaves adaptive subdivision, conformity at adjoining
edges, shader appearance, collision, lighting and play unchecked.
