# EXP-211 · Masonry and cut faces on five made walls

20 December 2026 · LWR 3.00.01 (`--game lab3`) · [F-999 and F-1000](../findings-register.md)

The baked control trial of [EXP-206](EXP-206-the-closing-maps-breaks-and-the-arch-after-d2.md) was built with
the height fog off, a little indirect light and native masonry chunks and debris on each of five made walls.
The low wall W1 still has a separate coping. Its thin cap carries no chunks of its own.

## Method

Staged the independent package on lab3 by its README (F-883). Verified both file hashes before and after copying.
Used one hidden session with the default squad, saving enabled, fog of war lifted and interface hidden. On the first
turn put the first soldier on (14, 20), at (-721, 623), then reselected him. Used `aim` on floor 0 and
`ExplodeIt 96 0 35` in the same console line as each camera move, waiting four seconds before the picture.
Radius 80 on W3 and W5 had left the two walls intact. W4 stayed whole as a reference.

| Wall | Blast x, y | Tiles rebuilt | Result |
| --- | --- | --- | --- |
| W1 with coping | -337, -49 | 18 | One end lost. A dark chunk appeared away from the break. |
| W2 without coping | -625, -49 | 18 | One end lost. A similar chunk appeared above W1. |
| W3, low | -1009, 527 | 19 | Only its west end stood. Its exposed face showed the interior texture. |
| W5, tall | -1009, 911 | 45 | A hole through the middle. Two chunks appeared near the soldier to the right. |

## Components and placement

**Counts passed, placement failed.** `getall XComFracDecoComponent m_DecoFracParent` and
`getall XComFracDebrisComponent m_DecoFracParent` each gave six components, with the same six parents (the
level's original and five walls). No stray chunks were visible before the breaks. In an unlit view straight
down on W1 and W2, one upright chunk stood over W1 and another well to its east. No pile could be seen at the
foot of either break. The count alone does not verify the instance transforms.

## Light on cut faces

The pictures used normal lighting. The colours are medians from rectangles inside the broken faces, in RGB
on a scale of 0 to 255. A low view from +y (`ViewLocation -577 -145 42 | SetOverheadCameraParameters 29 1500 -24
| SetCameraYaw 130`) showed W1 and W2 together.

| Picture | Face | Median RGB | What was visible |
| --- | --- | --- | --- |
| `w12-end` | W1, +y | 13, 11, 11 | Mottled texture in part, much darker under the coping. |
| `w12-end` | W2, +y | 22, 20, 17 | Texture across the cut. |
| `w3-cut` | W3, +x | 39, 36, 29 | Textured brown in the sun. |
| `w5-shadow` | W5, −x | 6, 5, 7 | Almost black. A 110 by 173 pixel patch ranged from 3 to 8 in red, 3 to 7 in green and 5 to 9 in blue. |

**Partial.** The shaded cut on W5 had measurable variation, but its texture was hard to make out even in a
close view from the west (`ViewLocation -960 815 150 | SetOverheadCameraParameters 13 1500 -23 | SetCameraYaw 186`).
The lit faces alone cannot settle the visibility of a face turned away from the sun.

## Cleanup and limits

The game did not crash. Ended with `send <out> quit` before a save or load. Both INIs and the save and profile
files matched their original hashes. No lab3 process or temporary DLL remained. The two package files stayed
staged until the end of the series. They were removed after verifying both hashes against the build.
The map pack stayed in place. Pictures and logs stay in the lab.
[EXP-212](EXP-212-wall-caps-debris-and-shaded-cuts.md) checked the positions and reloaded a save.
[EXP-213](EXP-213-wall-rubble-and-light.md) checked the final chunk and pile layout.
