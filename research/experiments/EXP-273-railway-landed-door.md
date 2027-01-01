# EXP-273 · The Forest Railway Scout door after damage

1 January 2027 · Enemy Within with LWR 3.01.00 · F-1087 · KB-236

[EXP-272](EXP-272-scout-threshold.md) checked a door that starts broken.
The landed Scout starts with the same actor intact. Does its sill support
a soldier after damage, and does enabling Floor open the intact door?

## Method

Use a fresh battle on the landed map. Check the mesh and health of
`XComDestructibleActor_100` at (−1376, −768, 64). Save on turn one.
Aim at the ground outside the centre of the door (−1393, −817) and use
`ExplodeIt 115 0 1000`. Confirm the swap from `SSWingDoorRev_B` to
`SSWingDoorRev_B_Destro` and save again.

Use [save_tiles.py](../../tools/lab/save_tiles.py) to read the nine cells
at X 34–36, Y 4–6, level 1. Count ordinary cost-one steps between rows
4 and 5 and between rows 5 and 6 in both directions. The full count is
four per column. Check the approach and interior floors separately.

The original landed build, revision 26, lost all 110 HP on the door.
The two adjacent rows still had floors at Z 66.06 and 75.05. The three
threshold cells had no floor and no crossing before or after the swap.

## Project changes

Enable Floor on that actor alone in each project. Keep the destroyed
state on the crash and the intact state on the landed map. Upgrade the
workspace copies before applying the change and compare against those
snapshots to separate the schema and exporter update from the edit.
Both comparisons showed one changed piece and no new compiler warnings
or errors. The editor kept the original project IDs and map pictures.

## Results

Repeat the same test with the landed Quick Build. The intact door
still had 110 HP. After the blast it had zero and the same wreck as
the original. The [saved tile records](../../tools/lab/save_tiles.py)
show the difference at the sill.

| Landed map | Sill floors while intact | Sill floors after damage | Ordinary links before → after |
| --- | ---: | ---: | ---: |
| Original | 0 | 0 | 0 → 0 |
| Floor enabled | 0 | 3 | 0 → 12 |

All three stops appeared at Z 78.82. The outside and inside rows kept
their original heights. The intact map's stored movement graph still
has no crossing. The six extra records in the panel on levels 1 and 2
have empty neighbour lists.

After both saves, place a soldier outside at (35, 4, 1) and reselect.
The soldier walked onto the sill and into the ship in two separate
`XGAbility_Move` actions. The paths measured 98 and 99 world units.
The soldier's Z went from 133.22 to 145.98 and then 142.20. The
picture shows the soldier on the sill. Only the centre was walked
inward. The reverse and the two other lanes were checked in the save.

## Full builds

Rebuilt crash revision 19 and landed revision 27 with lighting. Verified
the project and package hashes against each manifest. For each variant,
the Quick Build and full build agree on static flags, cover words and
locations, floor coordinates and normals, and link destinations, types
and costs. The full builds were checked offline.

Compared with the previous full builds, the crash gained only the three
sill floors and cover on the outer two. Its predicted routes cost 1 + 1
in both directions in every lane. The intact landed map changed no floor
or cover flags and the three tiles are still occupied. The cover audit
reported the same existing errors before and after on both maps, 193
on the crash and 170 on the landed version. This check only addressed
the doorway. Existing packs and battles were left alone.
