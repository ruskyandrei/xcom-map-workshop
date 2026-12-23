# EXP-241 · A shield on a slope and a detached canopy

23 December 2026. Compare Quick builds of the same independent crash map in
the isolated LWR 3 lab, with no enemies. Read the first-turn save before moving
and compare it to the built package. Tile numbers below count from the game's
world bounds. Pawn locations, cursor hits and floor samples have different Z
offsets.

## Road side of a tilted rock

At (39, 33, 0) the original package and save both had full cover toward +X
with a left lean (0x808). The floor sample was (1679, 1871, 50) on a 20 by 20
invisible floor spanning X 1670 to 1690. The cover point was (1699.62, 1871, 31).
The point's XY lies uphill, beyond the footing. The stored Z comes from the
cover probe, which starts inside the slope. It does not predict the pawn's Z.

Walk three tiles from the road side. The cursor indicated (1679, 1871, 114).
The selected soldier finished at (1699.64, 1870.98, 131.61) with no cover,
value 0 and flags 0. On selecting another soldier the first pawn returned
to (1679.02, 1870.98, 122.20). The distinction matters when reading back a move.

Move only the rock by −18 on X, leaving the slope and footing in place.
The built cover point moves to X 1681.62. The five approaches remain and the
other three adjacent stops retain 0x101, 0x2002 and 0x8c4cc. The cover words
of the two entire packages agree. In the second battle the soldier walked
the same three tiles and stopped at (1681.46, 1870.93, 123.41). The shield
showed 50. The unit reported cover true, value 50, flags 2056 (0x808) before
and after changing selection. This isolates the effect of moving the face
closer on this slope. It does not establish a general height threshold.

## Pump canopy

The four solid plates reach Z 314. The made structure has Floor enabled.
The original actor had path collision and allowed step-up and stopping.
It inherited disabled world geometry from the source piece. That excludes
the mesh from the engine line used by [find_floor](../../tools/bake/tile_build.py).
The mouse still hit it at Z 314.99. Neither the package nor the save had a
floor over the pumps at X 23–27, Y 35–43, level 4. A flying unit could move
above the canopy at Z 479. Toggling flight off reported an obstacle and the
unit stayed airborne. Targeting the roof centre with Grapple twice left the
soldier on the ground.

Enable world geometry and zero-extent blocking for colliding made structures
with Floor on. The same project canopy now has 45 valid destinations at Z 314.
The four corners have three neighbours on the roof, twenty edge tiles have
five and the other twenty-one have eight. The roof has no stairs or ladder.
The ground reachability check still reports it as isolated, as expected.

The second battle kept 44 available destinations at Z 314. The only exception
was (24, 37, 4). The game reported a Meld container at (239, 2255, 314), exactly
on that tile. Its column was occupied on levels 4 and 5. The new landing check
therefore used a clear tile.

From six tiles south of the leading edge, select Grapple, click the south
edge and confirm. The combat log recorded Grapple and the unit stood at
(239.05, 2076.02, 381.13), one column west of the target. Pressing Return
alone from the nearer approach had given no action.

The flight check exposed a second constraint. Toggling flight off failed near
the west edge and at the clear centre (335, 2447). The unit hovered at Z 415
and the game refused the landing with code 33 both times. The floor record
alone was insufficient. All 45 built destinations were partly occupied
(0x43a821) at the upper end of level 4.

## Changing the top plate

Increase only the upper plate's local top from 38 to 44. Its base, the three
other plates, both supports and the lights remain in place. The new top at
Z 320 lies just above the lower boundary of level 5. All 45 built destinations
move to level 5, lose both occupancy bits (0x4a2821) and keep their links.
The centre column has a single stop on the upper storey. The third battle
kept all 45 destinations at Z 320 with three, five or eight neighbours as
in the package. No Meld container spawned there. The same grapple from the
south reached (238.98, 2075.98, 387.12) on the first try.

The first long flight aimed at the centre ended west of the canopy at
(47, 2447, 415) with flight active. A two-tile move east from there reached
(238.98, 2446.99, 387.17). Flight was already off at the end of the move
and remained off on the following turn. A subsequent toggle took the unit
back into flight at Z 419.17. Toggling off explicitly succeeded at Z 383.02
with flight false and both soldiers standing on the canopy. A single long
order to the precise centre was not verified.
The test changed the height as well as the occupancy flags and does not
isolate the exact test used by the flight ability.

All three sessions ended normally. Lab files matched their pre-run hashes
and the map pack inventory was unchanged after each run.
