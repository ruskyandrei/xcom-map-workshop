# EXP-167 · Movement limits and sight in Tactical Preview

15 December 2026. A fresh turn-one Waterworks Abduction in the separate LWR 3 lab copy.
The quick build was the same revision 17 as [EXP-166](EXP-166-tactical-preview.md).
We used two soldiers and no initial enemies. We compared the live positions with the
[shared preview queries](../../tools/shapes/tactical_queries.py) on this package. Coordinates
below are zero-based floor tiles. No attacks were executed.

## Movement

After selecting the soldier again at (36,37,3), the game's pathing pawn reported
`StandardMoveLength` 13. It used a maximum cost of 13 for a standard move and 31 for a dash.
This matches truncating 13 × 2.4 and converting both limits to tile costs at 64/96.
The soldier's Mobility display read 8.6. LWR divides the internal stat by 1.5 and truncates
to one decimal place. Recover the internal stat before calculating either limit. Applying
the dash multiplier directly to the truncated display loses precision.

We read the actual adjusted destination, `DestinationReachability` and `bOutOfRange`
for each cursor placement. The table compares them with `range` and `route` at mobility 13.
All destinations were on level 3. Only plain links were needed.

| Destination | Preview cost in tiles | Game path cost | Both showed |
| --- | ---: | ---: | --- |
| 36,29 | 8 | 12 | Move |
| 36,28 | 9 | 14 | Dash |
| 36,20 | 17 | 26 | Dash |
| 36,17 | 20 | 30 | Dash |
| 36,16 | 21 | 32 | Out of reach |
| 37,29 | 8.414 | 13 | Move |
| 37,28 | 9.414 | 14 | Dash |
| 38,17 | 20.828 | 31 | Out of reach |
| 38,16 | 21.828 | 34 | Out of reach |

The integer path cost alone would give the wrong answer at (38,17).
The game reported 31 against a maximum of 31 with the out-of-range flag set.
The preview keeps the diagonal fractions, so 20.828 exceeds the dash limit of 20⅔.
The last row also shows why the link estimates do not establish an exact game cost.
This checked the movement preview before ordering a move. Ladders, doors and abilities
that change movement were outside this comparison.

## Sight along a lane

One Sectoid stood at (36,20,3), with the other soldier outside sight range.
From (36,38,3), the game showed the Sectoid as hidden and offered no target.
From (36,37,3), the shot view displayed a target at 17.0 tiles. Both agreed with
the 27 m [sight test](../../tools/bake/tile_sight.py). A target exactly 18 straight tiles
away can pass the outer distance check and still lie outside the visibility map.
This pair tests one straight direction with no help from a second observer.

## Changing height

We used a soldier and a Sectoid, the game's flight toggle, and cursor placement on the
same horizontal tiles. We read the unit positions, flight flags and cover flags in the log,
selected Standard Shot, and compared the offered target and breakdown with the [pair
query](../../tools/bake/tile_pair.py). A was (40,30,3) and B was (40,37,3).
The raised position was (40,30,6). A and B have no cover of their own.

| Shooter | Target | Preview and game |
| --- | --- | --- |
| B | A | Blocked, no target |
| B | A + 3 | Open shot, 7.3 tiles, height 3 |
| A | B | Blocked, no target |
| A + 3 | B | Open shot, 7.3 tiles, height 3 |

The raised target had no cover penalty. The raised shooter had Elevated Position and
the ground target had Enemy Exposed. The latter shot was available even though the
enemy list still said Hidden. For this check we read the selected shot itself. Selecting
another soldier and switching back had landed the raised shooter on the first attempt.
The second kept him selected and checked that he remained in flight through the shot view.
Grounded centres also shifted slightly within their floor cells.

On the bridge, a soldier at (41,33,3) could see the Sectoid three levels above (37,35,3).
Its cover flags were zero and the breakdown showed no cover penalty or flank. The same
ground tile had given Partial Cover in EXP-166. These checks exercised the game's flight
state on ordinary units. They do not establish abilities specific to a flying species,
every possible height or the result of a projectile in flight.

## Occupying the bridge step-out

The [earlier battle](EXP-166-tactical-preview.md) left the exact firing origin uncertain.
For the grounded pair (41,33,3) to (37,35,3), the preview finds only the left step-out
at (41,34,3). Placing a friendly soldier there left the enemy visible to the squad but
the first soldier had no available target. Moving only the friendly soldier away restored
a 4.5-tile shot with Partial Cover. The original two units retained identical coordinates
and cover flags throughout that comparison. This supports the predicted dependency on
the adjacent tile. It does not directly measure the origin of a projectile.

We used the final free and occupied readings after placing the target on the ground with
flight already off. Toggling flight off after placement had left its cover flags at zero.
The first breakdown then showed both Partial Cover and Enemy Exposed.

The game closed normally. Output redirection held the helper log open when the runner
tried to rewrite it on exit. We verified the captured game log against the original,
checked both restored configuration files against their backups and confirmed the
lab pack was back in place. See [F-414](../findings-register.md#f-414--movement-and-sight-limits-in-tactical-preview).
