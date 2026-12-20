# EXP-182 · Sight at mirrored roof edges

20 December 2026 · Workshop 0.11.1 · LWR 3.00.01 · [F-990](../findings-register.md#tiles-cover-and-placement)

## Two comparisons

Use the original `CSupplyShip_Wildfire` and the [two-roof build from EXP-180](EXP-180-wildfire-roof-sight.md#mirroring-to-the-west-cargo-roof).
Check [tactical pairs](../../tools/bake/tile_pair.py) both ways with ordinary units,
intact tiles and free step-outs. At Y 48–74 take wall stops on level 3 and roof
stops at level 6 or higher. East X ranges are 52–54 and 42–51, west 22–24 and 25–34.

1. Compare each side to its own original. All 14,982 east and 15,114 west pairs
   match both ways across builds. This includes unknown and out-of-range results.
2. Compare the two sides using X′ = 76 − X. This gives 66 × 227 matched pairs,
   excluding two extra west roof stops. On both builds 1,210 shots down and 58
   shots up are clear only on the east. None are clear only on the west.
   Mirroring the sight flags and swapping the ±X bits in memory left the differences
   unchanged. The available eye and lean samples correspond.

## Why

The [ray walk](../../tools/bake/tile_sight.py) counts eighths of tiles from the centre.
From offset 4, four positive steps reach 8 in the next tile. Four negative steps
reach 0, still in the original tile. It takes a fifth to enter the preceding tile.
On a diagonal this can reverse the order of horizontal and vertical crossings.

From (48,54,9) to (54,54,3) the eye ray crosses X 51 → 52 on level 7. Its west
counterpart from (28,54,9) to (22,54,3) crosses 25 → 24 on level 6. Both sides
are open at 7 and closed at 6. On the original map the west ray already failed
higher up the slope. The replacement changes which edge stops it.

A separate threshold matters for (49,61,8) to (53,61,3). The five-level drop
exceeds four horizontal steps. Moving one row either way makes the horizontal
sum five. The [steep-ray rule](../native/line-of-sight.md) switches the starting
height and the ray meets the lip at level 6 instead of 7.

## What a change would cost

Recompute the sight checks in X 23–27, Y 46–76, levels 4–8 with the west long
strip (`CoverBlock_copy27`) at its original top of 415. The sight bits agree with
the build. Lower only its top to 414 in memory. Holding other flags and movement
fixed, 25 horizontal sight bits change. The west shot clears. Of the 15,114 west
pairs, 3,015 previously blocked both ways now have at least one clear direction.
Clearing just the one edge at Y 54 opens 137 previously blocked pairs. These
counts measure changed exposure. Some of the new shots may be wanted.

Let A = (28,54,9), B = (22,54,3), C = (23,54,3), D = (26,54,7).
The original panel intersects the direct A → C sweep at floor plus 96,
while A → B passes clear. Compare the complete crossings of the eye rays,
including those beyond the first blocked edge.

- The first four crossings of A → C are exactly D → A in reverse.
- Its remaining six are crossings 5–10 of A → B.
- A closed face blocks both directions. The only alternative target sample
  available for B is C itself.

With these floors and lean options, preserving D → A and opening A → B
also opens A → C. This limits what a sight-only edit can achieve.

## Can the slope see one row and the lip see two?

Test the two exposed walkway rows on the east, outer X 54 and inner X 53.
At Y 55 all of the following endpoints have no lean and no floor at eye
level. Count crossings starting at 1. The ray walk with sight bits cleared
gives the full sequences. Opening a ray requires every crossing on it.

- Keep the shot from (48,55,9) to (54,55,3) and the shot from (50,55,7)
  to (53,55,3). This forces (49,55,8) to see (53,55,3). Its first two
  crossings are 3–4 of the first shot. Its last six are the second shot.
- Count X 49 as part of the lip too. To see the inner target one row off,
  (49,54,8) must see (53,55,3). That ray's crossings 6–9 together with
  crossings 1–6 of the original outer shot form the entire ray from
  (48,55,9) to (53,55,3). This exposes the inner target from the slope.

Thus neither boundary allows the full pattern with static sight blocks alone.
This conclusion holds for the present standing levels and cover samples.

## Battle check

Use one shooter and one grounded Sectoid in an isolated battle on revision 5.
After each placement read both visible-enemy lists and open Standard Shot.
No shots were fired.

| Soldier | Sectoid | Visibility | Standard Shot |
| --- | --- | --- | --- |
| (28,54,9) | (22,54,3) | Only the Sectoid sees the soldier | No target |
| (48,54,9) | (54,54,3) | Mutual | 100% |
| (49,60,8) | (53,61,3) | Neither | No target |
| (49,61,8) | (53,61,3) | Mutual | 100% |
| (49,62,8) | (53,61,3) | Neither | No target |
| (28,54,9) | (23,54,3) | Neither | No target |
| (26,54,7) | (28,54,9) | Mutual | 100% |

The original package and the lowered strip were tested offline. The game checks
used the unchanged revision 5 build.
