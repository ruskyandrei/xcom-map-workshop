# EXP-209 · Imported and stock glass under the same light

20 December 2026 · LWR 3.00.01 · one hidden lab3 run · [F-995 and F-996](../findings-register.md)

[EXP-196](EXP-196-cut-outs-glass-and-recipes-in-the-game.md) showed the imported glass tint in sunlight, but
the shaded side nearly disappeared over dark asphalt. [EXP-199](EXP-199-materials-made-from-pictures-by-day.md)
showed a faint veil on a stock window on a different map. Here the panes share a neutral floor, geometry,
orientation, lighting and camera so the difference can be measured.

## Setup

The baked variant `URB_CommercialStreet_G209` placed six closed panes about 96 wide, 96 high and 2.56 thick.
Their near corners were at y -1296 and z -12.8. The floor ran from x -48 to 976 and y -1488 to -1104.
The open gaps between the panes gave a reference at the same height in the picture. Tree shade crossed the floor.

| x | Material on the pane |
| ---: | --- |
| 0 | Opaque control from EXP-196 |
| 144 | The map's `ComKitWindows.Materials.ComKitWindowsGlass`, with its own shader permutation |
| 288 | The map's unmodified `GEN_MaterialParents.Master_Materials.PROP_Glass` |
| 432 | Imported blue pane from EXP-196, opacity factor 0.25 |
| 576 | Imported amber pane from EXP-196, opacity factor 0.6 |
| 720 | Imported black tint, opacity factor 0.1 |

The private build used `XMW_TRY_BASES=PROP_Glass/glass/recipe`. A scratch hook assigned the two controls their
stock materials before lighting. The other slots followed the regular writer. Reading back the package confirmed
the two controls and three separate `ReflectionMap` tint textures on instances of the master.

Both packages were checked against the manifest and installed in lab3 under the variant's own name with its
README map and landing entries. The run used `hidden_game.py --game lab3 --map URB_CommercialStreet_G209`
with the default LWR test squad and no aliens. The log recorded the variant's landing intro. After turn one
started, fog and the interface were hidden. `ViewLocation 408 -1296 38` framed the row with
`SetOverheadCameraParameters 48 1256 -33`. The screenshots were 1280 by 720.

## Results

**Shaded faces passed.** At yaw 115 the opaque control stayed solid. The floor showed through all five glass
panes with a faint veil. The outline of a tree shadow continued through the blue pane. The table gives mean
luma (0.2126 R + 0.7152 G + 0.0722 B on a 0 to 255 scale) at y 344 to 360, excluding each upper endpoint.

| x range in pixels | Surface over the shaded floor | Luma |
| --- | --- | ---: |
| 397 to 432 | Stock window | 134.1 |
| 470 to 499 | Open gap | 140.9 |
| 530 to 590 | Stock master | 133.2 |
| 630 to 655 | Open gap | 136.2 |
| 673 to 687 | Imported blue | 131.1 |

Each glass sample was slightly darker than the adjacent exposed floor. The small gradient between the open
gaps limits the comparison. These values show a similar veil and do not measure the shader's opacity.

**Lit tint passed.** At yaw 295 the mean RGB at y 318 to 350 was (214.8, 201.7, 203.0) through amber
(x 430 to 451), (204.6, 196.6, 203.9) in the gap (480 to 500) and (207.0, 200.5, 208.9) through blue
(520 to 554). A tree obscured the opaque end of the row. The second angle at yaw 255 showed that control
solid and the stock panes transparent, with the tree now at the other end.

The tested approximation is one tint with fixed opacity 0.1, as the default shader program shows in F-692.
Detailed images, variable opacity, normal maps, highlights and glow cannot be reproduced by this recipe.
The experiment covered baked lighting on LWR. Plain Enemy Within, a quick build and save/load were outside
this run. EXP-196 already checked the blue pane after a load.

The session ended with `quit`. Both configuration files matched their backups after restoration. The two
verified test packages and temporary DLLs were gone. The map pack and test slot stayed in place.
Screenshots and logs remain private.
