# EXP-212 · Wall caps, debris and shaded cuts

20 December 2026 · LWR 3.00.01 · [F-1001 and F-1002](../findings-register.md)

This repeats the breaks on W1, W3 and W5 from
[EXP-211](EXP-211-masonry-and-cut-faces.md). W1 and W3 now carry the coping on their top fragments.
The coping is 12 units high with 5 units of overhang and 6 at the ends. The build also converts the brick
chunks and rubble into the scaled level volume's coordinates and gives a deeply shaded cut a larger share
of nearby indirect light, still capped at 0.06 in linear light.

## Method

The independent map, revision 5, was staged in the lab3 copy under its own name. Both
package hashes matched the manifest before and after copying (map `E35CC3052C7A`, intro `E4BAD7CA26B0`).
The hidden session used the default LWR squad, saving enabled and no aliens, to keep the breaks in view.
The log showed the map's own dropship intro. Pictures were taken at 1280 by 720.

The first soldier stood at (−721, 623) after teleporting. Fog of war and the interface were hidden. Before
damage, all five walls were intact. The two new caps each had a continuous dark stripe along the top.
The deco and debris component lists each had six links, the original and five made walls.
The blast command was `ExplodeIt 96 0 35` using `aim --floor 0`. Each picture of a cut was taken after
the camera settled. W2 and W4 stayed intact as controls.

## Caps and debris

| Wall | Cursor x, y, z | Tiles queued for rebuild | Result |
| --- | --- | ---: | --- |
| W1 | −337, −49, 64 | 18 | One end gone. The cap stops at the new end. |
| W3 | −1009, 527, 64 | 19 | The west block and its own length of cap remain. |
| W5 | −1009, 911, 64 | 41 | Most of the lower row gone, with the upper row across the opening. |
| W5 at the cut | −1009, 815, 69 | 43 | The middle opened. A jagged dark chunk projects from the eastern end's exposed face. |

**Caps passed.** Neither low wall had a strip of coping hanging across its gap. The surface of each cap near
the break became mottled. From above in unlit mode the earlier detached upright pieces above the wall and
over the grass were gone.

**Rubble incomplete.** The exposed piece on W5 was at the cut. No pile was visible in any gap, even with
the baked shadows removed in unlit mode. After the first three hits the game reported the following values
for `PerInstanceBitfield`, in order, on components 3, 5 and 7 of the level volume.

| Wall | XComFracDecoComponent | XComFracDebrisComponent |
| --- | --- | --- |
| W1 | 8388609, 2, 3, 0 | 1, 2, 3, 0 |
| W3 | 8388608, 2, 3, 1 | 1, 2, 3, 0 |
| W5 | 8388612, 8388615, 8388613, 8388614, 8388608, 3, 2, 1 | 1, 2, 3, 0 |

The visible bit (0x800000) was set on some chunk entries and on none of these debris entries.
`nCachedFragmentsVisible` gave 4, 4 and 8 for both component types, so that count alone cannot establish
whether the piles are drawn.

## Cut lighting

The lit pictures reused the cameras in EXP-211. Each value is median RGB on the 0 to 255 scale. Rectangles
give x and y from the top left, then width and height.

| Face | Rectangle | EXP-211 | EXP-212 |
| --- | --- | --- | --- |
| W1, +y | 840, 344, 79, 75 | 13, 11, 11 | 28, 25, 21 |
| W3, +x | 469, 253, 18, 14 | 39, 36, 29 | 39, 36, 29 |
| W5, −x | 739, 223, 19, 76 | 6, 4, 7 | 6, 5, 7 |

W1's rough brown surface was clearer and W3's texture stayed readable. W5 still looked nearly black.
The W5 measure is from the second hit. A chunk obscured part of EXP-211's original rectangle, so this
comparison uses a smaller patch of the underlying face in both pictures.

## Save and reload

The current quicksave appeared on the Game 0 tab. The log recorded `LoadMap` with `LoadingSave` at
504.63 seconds. From the same two cameras, W1 and W3 retained the same gaps and surviving cap extents.
The dark baked shadows of the missing parts still lay across the grass. No new loose pieces appeared.

The session ended with `quit`. Original configurations, profile and saves matched the pre-run hashes.
The two temporary packages and the temporary DLLs were gone. The map pack and test slot were untouched.
The pictures remain in the lab. Plain Enemy Within and quick lighting were outside this trial.
