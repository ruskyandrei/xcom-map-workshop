# Asset library M1: the index of the game's materials over the whole install (A1 and A2)

Read on 18 December 2026 from `<LWR install>` (the settings' game install, Long War Rebalance) and the settings'
library of imported maps by [`material_index.py`](../../tools/viewer/material_index.py), into a scratch cache (never
the editor's own):

```
python -B tools/viewer/viewer.py materials scan --cache <scratch cache> --jobs 10
```

Static reads of the packages and the install's one shader cache, read-only; nothing was built or played. Names,
counts and sizes only. Findings F-460 to F-463 in the [register](../findings-register.md); the index's form is
[the editor's contracts](../editor-contracts.md) section 24. No plain Enemy Within install was there to read: every
number here is of Long War Rebalance's maps, which are Enemy Within's maps (the index and its rules read either).

## The scan

| | |
| --- | --- |
| Donor maps read | 156: the 152 base maps and streams of the install's map list (L0's) and 4 maps of the library of imported maps |
| Cold scan, ten workers | 34.2 s: the maps read in 26 s, then the merge (the shader cache opened, every material matched) |
| Warm scan (every record kept, a merge alone) | 4.7 to 8.5 s |
| The same through a workspace's own test server (`mapmaker looks material --scan`, six workers, 152 maps, the shader cache decompressed for the first time) | 70 s |
| A cold `resolve` of two paths (17 holder maps read whole) / again | 23.5 s / 2.5 s |
| On disk | the records 39.6 MB (about 250 KB a map), `index.json` 15.6 MB; the shader cache's decompressed copy is the one the export keeps |

## Against L0's whole-install numbers

| | L0 (F-431) | The index |
| --- | --- | --- |
| Materials (distinct paths) held by the game's maps | 5,025 | 5,025 (and 198 held only by imported maps) |
| Instances | 4,256 | 4,256 |
| Roots | 782 | 782 |
| Instances with a permutation of their own | 1,607 | 1,607 |
| Roots no map holds (41 in L0) | 41 | 41 roots, 165 materials (every one a decal or effect master: charred, blood, weapon scars) |

Of the 5,025, 1,333 are a map's own instances under its level (`TheWorld.PersistentLevel.<actor>.<component>.<name>`,
made for one placed piece, mostly a tint): their closure is refused (`not an asset of the donor`) and the index marks
them `level`, never a search's answer. That leaves 3,692 materials with a path of their own (741 `Material`, 2,923
instances, 28 `MaterialInstanceTimeVarying`), under the same 782 roots.

## A1: shaders over the whole install

- Every material whose root a map holds has a shader map in the install's shader cache: 4,826 by the exact rule and
  34 by values only (`material_programs.match`), 867 maps in all. None has none.
- Every one of those 4,860 maps has FLocalVertexFactory shaders, the factory that draws plain and fracturing meshes
  alike (F-430). Other factories: GPU skin 3,066, instanced static mesh 1,286, particles (five kinds) 589, spline mesh
  50, decal 42.
- So the index's support never says `incompatible` on this install: a plain piece is `played` for 236 materials (the
  `PROP_Objects` instances with no permutation, EXP-146), `measured` for 1,907 (the game's maps draw them on plain
  sections), `untested` for 1,384; a fracturing piece `measured` for 308, `untested` for 3,219. The 165 under roots
  no map holds are `unknown`, kept apart from incompatible.
- Of the 3,692 with a path of their own: 2,076 draw with no permutation, 1,607 with their own, 9 with a parent's.
  Blend: opaque 1,409, masked 1,327, translucent 557, additive 155, modulate 62, alpha composite 17. Lighting: Phong
  2,673, unlit 706, custom 80, non-directional 66, anisotropic 2. Two-sided 319.
- 86 paths are held in more than one version (T-31's exceptions): vectors differ in 78, textures in 4, the parent in
  3, scalars in 3, the permutation in 2, the resource and compiled list in 1. The index takes the version most game
  maps hold and lists the others; none is ever the source.
- A copy of a material brings a median of 19,267 bytes of exports (the 90th percentile 48,702), its textures' large
  mips streaming from the install's texture caches; the largest is a globe's movie texture's (4.2 MB), whose closure
  is refused (a `TextureMovie` has no native layout here).

## A2: the world repeat of each material

The repeat is measured on every placed mesh section that draws a material, by `tools/shapes/kit.py`'s density rule
(the world units one repeat of texture coordinate 0 spans along u and v), weighted by the section's area and count,
with its 10th and 90th percentile; the band catalogue's measure is taken where it has the material.

| Tiling, of the 3,692 with a path of their own | |
| --- | --- |
| `tiles`: the uses run past one repeat and agree on it | 1,000 |
| `once`: every use lies within one repeat (an unwrapped prop, a sheet of parts, an atlas) | 943 |
| `ambiguous`: the uses disagree (214), some tile and some do not (90), or the band catalogue measured it mixed (15) | 319 |
| `bands`: a trim strip, from the band catalogue | 46 |
| `unknown`: no placed mesh draws it (particles, decals, skeletal meshes, the interface, a script's) | 1,384 |

- The tiling materials' repeat: median 204 units, quartiles 191 and 384. The commonest are 192 by 192 (196
  materials, two tiles), 96 by 192 (65), 320 by 320 (25), 96 by 96 (17) and 288 by 288 (16).
- Against the band catalogue (`tools/bake/looks/bands.json`, 68 materials): the measure from the uses agrees within
  10% for 47 and differs for 21 (bands along u 10, along v 5, mixed 5, tiles 1), where the catalogue measured its
  kit piece and the uses span other pieces too. The index keeps the catalogue's measure for these and the uses'
  beside it (`measured`).
- Against the ground looks (`ground.json`, 192 looks): of the 109 whose material tiles, 70 agree within 10% with the
  index's median and 39 do not; the spread of those uses runs from about 0.75 to 1.2 of the median. One look's piece
  stretches its material along u (1,683 units a repeat where every other use has 192).
- The wall and slab looks' materials: of the wall looks' 1,557 slots, 1,144 draw a material that tiles, 318 one that
  lies within one repeat, 81 an ambiguous one, 14 a band; of the slab looks' 132, 122 tile, 5 are ambiguous, 3 lie
  within one, and 2 (the subway car's roofs) name no material.
