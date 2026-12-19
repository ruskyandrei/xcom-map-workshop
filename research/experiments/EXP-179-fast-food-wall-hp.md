# EXP-179 · One HE grenade against 80 HP walls on Fast Food

19 December 2026 · Workshop 0.11.1 · LWR 3.00.01 · [F-424](../findings-register.md#damage-and-glass)

## Setup

A report showed a breach after one grenade on an edit of `URB_FastFood_EWI`. The saved project
and build snapshot agreed. All 14 durability edits were Custom 80 on original fracturing actors.
The quick build reported 14 successful readbacks. Rebuilding from the snapshot with the same
source map reproduced both package hashes in the report. In the compressed map each actor
owned a separate toughness with 80 HP. All 14 retained their original fragment columns.

The pictured `URBBank_WallRearA_FRACTURED` is `XComFracLevelActor_7`. Its 24 damage columns
list 60 fragments twice and 12 once. The adjoining `URBBank_WallDine_FRACTURED` is
`XComFracLevelActor_20`. Both originally lacked toughness. The game normally gives such
fragments 1 HP. See [the damage calculation](../native/frac-hold.md) and
[how neighbouring columns pass damage](../native/frac-neighbours.md).

## Matched throws

The lab already had a map pack with the same package name. The first launch stopped at a
duplicate name. Both battles below used [Workshop's Play names](../../tools/viewer/play_names.py)
and the verified map bytes. The lab test slot was restored after each run.

Start two fresh battles with the [lab driver](../../tools/lab/hidden_game.py), saving enabled,
no aliens and the default LWR test squad. In the second battle give the first soldier Sapper
(`GivePerk 59`). Place the soldier at (−145, 143, 67) and throw one HE grenade into the corner
by the door and window. Both rear-wall `LastHitInfo` records gave the same impact point
(−280.315, −271.262, −13.000). Read `getall XComFracLevelActor ChunkHealth` on entry and
after each throw. All 483 fragments on the 14 edited pieces started at 80 HP in both battles.

The counts below are fragments at each remaining HP. Negative HP means the fragment broke.

| Wall | Throw | 80 HP | 45 HP | 10 HP | −60 HP |
| --- | --- | ---: | ---: | ---: | ---: |
| Rear A | Ordinary HE | 57 | 3 | 12 | 0 |
| Rear A | HE with Sapper | 54 | 0 | 3 | 15 |
| Dine | Ordinary HE | 66 | 6 | 6 | 0 |
| Dine | HE with Sapper | 66 | 0 | 6 | 6 |

The game logged 35 environmental damage for ordinary HE and 70 with Sapper. Rear A's
columns 2 and 4 both list fragment 6. The ordinary throw left it at 80 − 2 × 35 = 10 HP.
With Sapper it reached 80 − 2 × 70 = −60 HP. A fragment can also take damage from an
adjoining wall. A count of its own columns alone cannot predict every hit at a joint.

## Controls and limits

After the ordinary throw, a separate `ExplodeIt 240 1 70` at (−337, 527, 64) broke 12
previously untouched fragments of Rear A. The 12 fragments at 10 HP from the grenade
still had 10. A further `ExplodeIt 240 1 35` at (−241, −145, 64) took those 12 to −60.
These two blasts were console controls. Neither was part of the matched throws.

Custom HP worked on the original walls. Sapper reproduced a breach with one grenade.
The report did not capture the thrower's perks, impact point or prior damage, so the
original cause remains uncertain. Use fresh battles, the same aim and the intended perks
when tuning a wall. The measurements give no universal grenade-proof HP value.
