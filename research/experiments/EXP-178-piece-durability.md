# EXP-178 · Durability of identical walls and props in battle

18 December 2026 · LWR 3.00.01 · [F-423](../findings-register.md#damage-and-glass)

## Setup

A quick build of a cleared URB_Bar with flat ground at Z 1, the standard landing, no patch levels and no
aliens. In one tactical mission in the LWR v3 lab, four independent copies of each piece differed only
in placement and durability. X centres in order were −1968, −816, 336 and 1488, twelve tiles apart.

- At Y 576 each made wall used the Bar's inside wall B (`XComDecoFracLevelActor_17`), seed 2218,
  480 wide by 24 thick by 200 high, with no openings or joints. Each had 15 fragments.
- At Y −528 each metal trash can used `XComDestructibleActor_0` (Trashcan_B).
- The four choices in each row were Custom 1, Default, Custom 300 and Indestructible.
  Default came from the donor, 80 per masonry fragment and 90 for the whole metal can.

[The lab driver](../../tools/lab/hidden_game.py) aimed the game's `ExplodeIt 192 1 35` at the tile just
south of each target. The cursor read Y 527 by each wall and −625 by each can, Z 65, X one unit short
of the centre. The radius was 192 game units. The explosion carried 35 world damage. The game decided
how much each piece lost. Each wall took two blasts at that point. The 1 HP can was destroyed on its
first hit. The other three took five blasts each. Finally every site took a wider, stronger blast,
`ExplodeIt 336 1 1000`. These were controlled console blasts. No soldier fired a weapon.

Read the actors' `ChunkHealth`, `Health` and `TotalHealth` with `getall` before damage and at each stage.
Read blocking in both directions across the five wall tiles and occupancy at each can from the
[tactical saves](../../tools/lab/save_tiles.py). No save was loaded between hits.

## Results

### Made walls

Each number is the count of fragments with positive HP out of 15.

| Setting | Start | One 35 hit | Two 35 hits | After 1000 |
| --- | ---: | ---: | ---: | ---: |
| Custom 1 | 15 | 2 | 2 | 0 |
| Default 80 | 15 | 13 | 7 | 0 |
| Custom 300 | 15 | 15 | 14 | 0 |
| Indestructible | 15 | 15 | 15 | 15 |

The three breakable walls started with the chosen HP on every fragment. Each had ten damage columns.
Fragment 12 was in six of them. On the 300 HP wall it went from 300 to 90 to −120, losing **210 per blast**.
The same fragment on the default wall went from 80 to −130 on the first blast. This matches
[the native damage calculation](../native/frac-hold.md). Each affected column charges the hit separately.
The protected wall had no damage columns. All 15 fragments kept their original 80 HP throughout.

After two hits the picture showed a large gap in the default wall, a notch at the top of the 300 HP wall
and an intact protected wall. In the save the default wall had two crossings open. The 300 HP wall and
the protected wall still blocked all five. After the heavy blast only the protected wall stood. The
centres of all three other walls were open. The westernmost crossing at the former 300 HP wall still
had a blocking flag. A close view showed rubble there and the game reported a
`XComDestructibleDebrisActor` at (143, 575, 1). No wall fragment there had any HP left.

### Metal cans

Each number is the live actor's remaining HP.

| Setting | Start | One 35 hit | Five 35 hits on survivors | After 1000 |
| --- | ---: | ---: | ---: | ---: |
| Custom 1 | 1 | 0 | Already destroyed | 0 |
| Default 90 | 90 | 73 | 0 | 0 |
| Custom 300 | 300 | 283 | 150 | 0 |
| Indestructible | 90 | 90 | 90 | 90 |

Each can's tile was occupied while the can had HP and free once destroyed. The protected can remained
at 90 of 90 and its tile stayed occupied. A blast's world damage does not predict the exact HP a prop loses.

**Passed** for both kinds. The run logged no bad fragment or column indices and no request to rebuild
pathing. The console blast produced the same missing-instigator script warnings seen in
[EXP-141](EXP-141-rule-1-kept-change.md). The check covers these independent pieces in one live battle.
It did not test save loading, parent-linked destruction, gunfire or a different game version.
