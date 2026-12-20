# EXP-223 · Bounding terrain paint replay

20 December 2026 · LWR 3 · [F-1017](../findings-register.md)

## Long roads

Use a free GroundForest Dirt patch at standard detail, 96 units per tile, Z −2 to 4.
For side W, take 512 equally spaced u in [0, 1] and draw a road through
(Wu, W(0.5 + 0.105 sin(2πu))). Use a 192-unit round brush at strength 0.612 and
hardness 0.724. For the heavier case repeat 32 times, alternating earth and grass,
with an extra 80 sin(i) units of Y at pass i starting at zero. Keep the clip at the
whole patch. No picture assets are needed.

| Tiles | Passes | Vertices | Triangles | Preview ms, first / next two | GLB bytes |
| --- | ---: | ---: | ---: | --- | ---: |
| 8 × 8 | 1 | 363 | 648 | 12.9 / 2.3 / 2.1 | 35,284 |
| 63 × 63 | 1 | 2,187 | 4,278 | 11.2 / 4.2 / 4.3 | 210,196 |
| 128 × 128 | 1 | 4,269 | 8,390 | 9.0 / 6.9 / 7.1 | 409,448 |
| 256 × 256 | 1 | 8,543 | 16,830 | 18.4 / 10.2 / 10.2 | 818,460 |
| 128 × 128 | 32 | 5,989 | 11,822 | 163.8 / 69.1 / 68.3 | 574,472 |
| 256 × 256 | 32 | 11,991 | 23,718 | 251.9 / 75.4 / 75.3 | 1,149,380 |

Time [the viewer's GLB generator](../../tools/viewer/generated.py) in one Python process,
with a new mesh cache each time and reusable coverage. All three outputs matched byte
for byte per row. Six 512-point paths winding over 92% of a 3,751.13 × 3,498.04 patch
with a 451.996-unit brush took 109 / 27 / 27 ms. These times exclude transport and display.

Build the two heavier cases as Quick maps on a flat 63 × 63 New map grown to the
stated grid with nine levels. Place the patch at the southwest corner. Reopen the
compressed package, check both file digests, read the actual grid and compare the
mesh to the preview. Every position, index, colour byte and both UVs at native precision
matched. The physical material stayed PM_Grass. Neither Build omitted any records.

| Tiles | Project SHA-256 prefix | Map prefix | Build seconds | Distinct colours |
| --- | --- | --- | ---: | ---: |
| 128 × 128 | e0cdadef71a2 | 9c37917e8f76 | 24.65 | 213 |
| 256 × 256 | 9a08f3cce65e | 2dc47a054268 | 64.82 | 218 |

## Limits

On 8 × 8, draw 20,000 two-point strokes with the same brush and end offset (12, 6).
Alternate grass and earth starting with earth. Start each stroke at (384, 384), then
try starts (317i mod 768, (139i + floor(i/23)) mod 768). Clear coverage between runs.
Across three pairs in alternating order, median replay took 2.16 s at one spot and
5.88 s dispersed. Each case kept one GLB digest across runs. Both are expensive
enough to keep off the input thread. A dispersed 32 × 32 case exceeded 64 million
sample updates. On 128 × 128 it exceeded 60,000 vertices.

The validators accepted 200,000 repeated path points and exactly 8,388,608 compact
JSON bytes. One extra point, stroke or byte failed with the corresponding limit.
Each stroke is charged separately to avoid serializing a second oversized document.

Overlapping Smooth passes exposed a separate cost. A small number of new lattice
sites per pass can still retain interpolation weights for a growing number of old
samples. The [sampler](../../tools/bake/paint_field.py) now charges all passes against
the same scan and segment budgets. It limits composition to 64 million sample updates
per evaluation and smoothing to 4,194,304 visits, 524,288 affected inputs and 262,144
extra sites. Repeating the spot case with Smooth at spacing 48 stopped in 742 ms.
[Regression tests](../../tools/bake/tests/test_surface_paint.py) check refusal before
building excess interpolation arrays or scatter dabs.

These trials cover native geometry, replay and Quick package export. They do not
measure browser frame rate or establish that a 256 × 256 battle fits in game memory.
