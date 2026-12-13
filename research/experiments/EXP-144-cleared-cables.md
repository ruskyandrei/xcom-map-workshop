# EXP-144 · Overhead wires after clearing the pieces

13 December 2026, Enemy Within with Long War Rebalance. A rebuilt map on the Trainyard base had a new building, two bridges and no power poles in the play area.

## Reproduction

1. Open Trainyard, clear its pieces, and put a playable floor under the former south power line.
2. Build and play. Look down across the strip near world Y −1680, from X 1583 towards X 2447.
3. Compare the view with the editor, list the locations of `XComCable` and `XComCablePoint` in the battle, and inspect the persistent level's live actor slots in the built package.

Three black wires crossed the new entrance in the game. No wire appeared in the editor. Both the live battle and the built level listed 18 cables and 30 cable points. The three cables at the entrance had pivots near X 1689, 1763 and 1839, Y −2230, Z 549. Their end points span Y −3312 to −1147.

## Why they stayed

The editor writes deletion records for the poles. Wires are separate actors that the editor does not list. They used to survive even when the Build cleared the other actors that belong to the pieces. A cable uses `PointA` and `PointB` to name its ends. Several cables can use the same end point, and the point's `Owner` can name a different cable.

## Checks

- [The clearing tests](../../tools/bake/tests/test_clear_level.py) reproduced the problem before the fix. The actor slots still held every cable after a full piece clear and still held the three crossing wires for a short strip spanning X 1500 to 2000 and Y −1760 to −1600.
- [The Build](../../tools/bake/native_copy.py) now removes cables with the pieces. Keeping outside scenery clips the line segment between the two end points against the horizontal play area. A span touching the area goes. The end points of surviving wires stay. The strip test catches a check that looks only at the ends or the pivot, all three of which lie outside it.
- After a piece clear the new level has no listed cable or cable point. Clearing effects alone leaves both sets alone. The other clearing tests cover cursor floors, volumes, lights and events.
- In a second fully lit build the battle reported no actors of either class. The same entrance, bridge approaches and open yard were visible without the hanging lines. The first check used Data Recovery and the second used Abduction. In both cases the original cables belonged to the persistent level. The package check and tests isolate the effect of clearing the pieces from the change in mission.
