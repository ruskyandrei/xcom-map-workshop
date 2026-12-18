# Asset library M2: which game materials can be offered on which made piece

Made on 18 December 2026 from the material index (version 2) of `<LWR install>` in a scratch cache, by
[`material_fit.py`](../../tools/viewer/material_fit.py):

```
python -B tools/viewer/viewer.py materials scan --cache <scratch cache> --jobs 8
python -B tools/viewer/material_fit.py --cache <scratch cache> --out asset-library-m2-fitness-2026-12-18.json
```

The numbers are in [asset-library-m2-fitness-2026-12-18.json](asset-library-m2-fitness-2026-12-18.json); findings F-594
and F-595 in the [register](../findings-register.md). Nothing was run in the game.

## The rule

`fitness(entry, use)` reads an index entry alone. The uses: `plain` (a made shape), `fracturing` (a made wall, a made
breakable floor or roof), `ground` (a ground shape). A material is **refused** only for what would show wrong in the
game; **unknown** where nothing says; otherwise **offered**, with its evidence (`played` by a game run, `measured`:
the game's maps draw it on that kind of piece, `inferred`: its shaders and usage fit a kind the game does not draw it
on) and notes (cut-out, see-through, two-sided, unlit, painted, no repeat, a band, a break's look).

| Reason | Words | Measured or read |
| --- | --- | --- |
| `not-indexed` | no map holds the path | the index |
| `level` | a map's own instance under its level, made for one placed piece | the index (M1) |
| `refused` | no holder's copy can be brought | the index's closure |
| `shaders` | the install's shader cache has no compiled shaders for it, or none for `FLocalVertexFactory` | A1 (F-430) |
| `failed` | a game run saw it fail (none yet) | the support table |
| `no-static-lighting` | its root lacks `bUsedWithStaticLighting`, and a made piece is lightmapped | F-594 |
| `shaders-unknown`, `usage-unknown` (unknown) | its root is in no map read, or the shader cache was not read | the index |

## The counts over the install

Of 5,025 game materials (198 more only in the library of imported maps, left out):

| Use | Offered | of them played, measured, inferred | Refused | Unknown |
| --- | --- | --- | --- | --- |
| plain (a made shape) | 2,954 | 236, 1,894, 824 | 1,906 | 165 |
| ground (a ground shape) | 2,954 | 236, 1,894, 824 | 1,906 | 165 |
| fracturing (a made wall, floor or roof) | 2,954 | 0, 308, 2,646 | 1,906 | 165 |

- **The reasons for refusal** (one material may have two): a map's own instance 1,333; no static lighting usage 573;
  no copy can be brought 1. None lacks its shaders: the 165 whose root no map holds are unknown instead.
- **The 573 without the usage** are effects and interface materials: 305 translucent, 134 additive, 469 unlit; by
  root package FX_Environmental 42, FX_Lens_Flares 27, FX_SmokeB 27, FX_Destruction 26, FX_Debris 25. Their roots'
  usage is particle sprites (156), none at all (150), particle sprites with sub-UV (115), lens flares (27).
- **Notes on the offered ones** (each use): cut-out (masked) 1,265; see-through 315; two-sided 209; unlit 237; the
  game's pieces paint it 284; no repeat to tile by (an unwrapped sheet) 931; repeat ambiguous 318, unknown 660; a band
  46; another version held by some map 8. On a fracturing piece 236 have a twin (`_Destroyed`), the rest keep their
  look when broken.
- **Played** is PROP_Objects with no permutation on a plain piece (EXP-146), on Long War Rebalance only: on plain Enemy
  Within those 236 count as measured.

## What predicts a material's use on a fracturing piece

Not the fracturing usage: of the 320 materials the game's maps draw on fracturing components, 204 have roots without
`bUsedWithFracturedMeshes` (L0's F-430 found the same of the candidate bases), and the cooked game does not refuse a
material for lacking it (F-594). What every material the game draws on a lit piece has is a shader map with
`FLocalVertexFactory`, which plain and fracturing meshes both draw with, and `bUsedWithStaticLighting`: of 3,630
materials drawn on placed plain or fracturing meshes, 3,617 have it, and the 13 that do not are effects and interface
materials (a shadow caster's black, a fire's glow dome, cover arrows). So the fitness offers a material on a fracturing
piece where those two hold (inferred where the game's maps never draw it so: 2,646, most of them PROP_Objects 616,
PROP_DifEms_Nrm 336, BLDG_Enterable 140, BLDG_Accessories 130), and its look once broken follows F-590: its twin
where the game's maps give it one.

The roots the game does draw on fracturing pieces (measured): BLDG_Enterable 110, BLDG_Accessories 71, BLDG_Floors
48, PROP_Objects 25, PROP_DifEms_Nrm 15, VEH_Objects 6.

## On plain Enemy Within

The index is of the Firaxis maps, which Long War Rebalance does not change, and the rule reads no Long War file; only
`played` is per install (the support table's runs). A plain install would need its own index (Cache everything) and
its shader cache read the same way.
