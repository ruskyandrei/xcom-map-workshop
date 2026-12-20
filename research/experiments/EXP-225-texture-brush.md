# EXP-225 · Independent textures on a large ground piece

20 December 2026 · LWR · [F-1019](../findings-register.md#f-1019--a-ground-brush-can-mix-independent-game-and-library-pictures-on-a-large-top)

## Question

Can a brush combine pictures from unrelated materials over the selected ground, across
more than sixteen pages, with the same result after saving and building?

## Checks

1. Use a drawn 4,350.67 × 5,102.26 × 8 patch on a 63 × 63 New map. The donor is
   `URB_CommercialStreet`'s `CSO_RoofPlane_16x16` with `Asphault.Materials.AsphaltA`.
   Keep the original mapping. Paint a winding sand track with a round brush, then a square
   wood stamp and a straight wood strip across the track. Use a Workshop sand material
   with a normal map and the game's `TexLibrary_Floor.Materials.FloorWood_ADark`.
2. Build with lighting and open the result in an isolated battle. The sand ran to both ends,
   the isolated wood stamp was square and the wood strip covered both asphalt and sand.
   The six soldiers stood on the crossing. One walked six tiles from the strip onto sand.
3. Repeat from the browser on a clean copy. Select the sand picture under Mine, drag with
   a round brush, then choose wood under Game and drag with a square brush. Undo, redo,
   save and reopen. The editor recovered both strokes and all 43 slots. Quick Build that
   saved project and open it in a second battle. The two textures crossed as in the editor.
4. Reverse the sources on another copy. Assign the Workshop sand as the base, brush game
   asphalt and wood over it, save and reopen. Quick Build and launch in a third battle.
   Sand covered the background with the round asphalt path under the square-edged wood strip.
   Each session closed with its configuration restored and the temporary packages removed.

## Readback and limits

The first two builds had one original side slot and 6 × 7 top slots. The pages kept
`PhysicalMaterials.PM_AsphaltTarRoof`. For each build decode all ten inline DXT1 levels
and compare filtered taps on both sides of all 71 shared edges, for diffuse, normal and packed
maps. Maximum difference was zero. The [mesh tests](../../tools/bake/tests/test_texture_ground.py)
cover the original collision and lightmap coordinates.

The scanned library offered 2,845 materials and 115 additional colour inputs. Resolution and
decode checks covered 2,069 distinct texture paths and four saved water colours. All 193
catalogued ground looks produced meshes on patches, blocks and ramps. These checks establish
source readability and geometry. Only the combinations above were played.

A first preview request on the deployed editor took 3.78 seconds for all 42 pages and
returned about 82 MB. A small dab with those keys known changed one page, about 2 MB
in 0.10 seconds. One continuous 1,201-point stroke with 16 passes, diameter 451.996,
hardness 72.4% and strength 61.2% returned all 42 pages in 3.03 seconds. The stroke
test used the saved two-stroke project as input and did not modify it. Timings include
the local response and JSON decoding, before drawing.
Large first previews still cost time and memory. Beyond 256 pages sample spacing increases.
Shader-only materials without a usable picture cannot supply a brush. Animation, glow,
cut-outs, reflections and transparency are outside the static colour blend.
