# EXP-213 · Brick piles and shaded wall cuts

20 December 2026 · LWR 3.00.01 · [F-1003 and F-1004](../findings-register.md)

[EXP-212](EXP-212-wall-caps-debris-and-shaded-cuts.md) showed that the coping broke with the wall, but
the rubble never appeared. This trial gave each rubble pile the index of its ground-level gameplay column.
Chunks at the cut still follow fragment indices. The build also enlarged the chunks, mapped the coping
from the donor's top and changed the light on dark cuts in made walls.

## Method

The three baked builds used revision 5 of an independent map under its own name in lab3. The SHA-256
prefixes were `6420A4297F17` for EXP-213, `6A689346F0A6` for EXP-213b and `09E8E4C4859E` for EXP-213c,
all with intro `136E5B344698`. Each package matched its manifest before and after copying.
The hidden runs used the default LWR squad with no aliens and the first soldier at (−721, 623).
Fog of war and the interface were hidden. Pictures were taken at 1280 by 720.

The first run repeated the floor 0 blasts from EXP-212 with `ExplodeIt 96 0 35`. The unbroken walls had
no visible chunks or piles. The dark stripe across the tops of W1 and W3 was gone.

## Piles

| Wall | Cursor x, y, z | Tiles queued | Debris indices before damage | Visible indices after hit |
| --- | --- | ---: | --- | --- |
| W1 | −337, −49, 64 | 18 | 1, 3, 5, 7, 9 | 7, 9 |
| W3 | −1009, 527, 64 | 19 | 1, 3, 5, 7 | 5, 7 |
| W5 | −1009, 911, 64 | 41 | 1, 4, 7, 10 | 7, 10 |
| W5 at the cut | −1009, 815, 69 | 43 | 1, 4, 7, 10 | 4, 7, 10 |

The game set bit 0x800000 on those indices in `XComFracDebrisComponent.PerInstanceBitfield`.
For example, W3 went from `1, 3, 5, 7` to `8388613, 8388615, 3, 1`. W2 and W4 stayed intact and their
bits stayed clear. The lit pictures and the unlit overhead views showed piles of individual bricks
and chips in the gaps. W5's first hit removed most of the bottom row. The second opened the middle,
leaving two upper sections without the lower bricks beneath them.

## Cut lighting

The target for a dark cut now uses 35% of nearby bounce plus 6% of mean direct light on the outside
of the wall, capped at 0.12 linear. The table gives median RGB out of 255 from matched lit pictures.
Rectangles give x and y from the top left, then width and height. The smaller rectangles avoid
the larger chunks.

| Face | Rectangle | EXP-212 | EXP-213 |
| --- | --- | --- | --- |
| W1, +y | 839, 328, 16, 77 | 28, 25, 21 | 28, 26, 21 |
| W3, +x | 501, 226, 9, 19 | 37, 33, 22 | 38, 34, 23 |
| W5, −x after the second hit | 747, 223, 11, 54 | 6, 5, 7 | 9, 7, 9 |

W1 and W3 had a readable rough brown surface. W5 gained a little light but still looked almost black.
A dark jagged chunk covered much of its cut.

## Chunks through the coping

The enlarged chunks pierced the cap after the blast. W1 had a small dark fleck, W3 a prominent lump,
and W5 several points. They showed in unlit views too. The second build constrained the rotated
chunk's height using the bounds of the donor mesh. A check of 12,796 vertices with the actual instance
and volume transforms found no points above the allowed tops on any of the five walls. On W3 the
count above z 76 fell from 304 to zero and the maximum z from 96.731 to 72.792.

In EXP-213b the same W3 hit and camera showed clear coping and the brick pile. In a 78 by 52 pixel
rectangle at (355, 152) on the cap, the number of pixels with all channels below 70 fell from 1,271
to zero. The first build's oversized shard also overlapped the original EXP-212 W3 light sample.
With only the chunk transform changed, that patch returned from 49.5, 46, 33 to 39, 36, 29. The
smaller W3 sample in the table gave the same result on both builds.

Both W5 hits in EXP-213b repeated the original breaks and piles. The coping stayed clear and the shard
on the shaded side fitted within the cut's height. The W5 light sample was unchanged. The side view
also showed shards through the undamaged outer ends of W3 and W5.

## Outer ends

EXP-213c adjusted the chunk's position and size to keep it inside the ends and thickness of the wall
while allowing it to project into a break. The check of all 12,796 vertices passed on all three axes.
The repeat of the W3 hit and the first hit on W5 showed clear tops and no spikes at the intact ends.
Bricks still showed in the breaks and in piles on the ground. In the picture after the first W5 hit,
two small rectangles next to the ends now showed grass. The number of pixels with all channels
below 45 fell from 59 to zero beside W3 (171, 174, 15, 12) and from 247 to zero beside W5
(237, 302, 25, 36).

After the second W5 hit the intact ends and coping were still clear. Large jagged pieces projected
from the two broken faces into the gap. The dark W5 sample still measured 9, 7, 9. Both upper wall
remnants still lacked support underneath.

## Limits and cleanup

The two follow-ups repeated W3 and W5. The check of W1 after the changes was by vertex positions.
These runs covered baked lighting in Long War Rebalance. Saving was off. EXP-212 covered a reload
before the change to pile indices.

All three sessions ended with `quit`. Original configurations, saves and profile matched the pre-run
hashes each time. The lab3 process, two test packages and temporary DLLs were gone after each run.
The map pack and test slot were untouched. Pictures and logs stay in the lab.
