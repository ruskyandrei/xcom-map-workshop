# EXP-249 · Sight to the drone on the Farm Complete road

27 December 2026 · LWR 3.00.02 · F-1062

## Reconstructing the positions

The central drone in a turn-three Small Scout crash battle was providing
Forward Targeting. The question was whether the farm road hid it from
everyone in view. Using the ground contact points of the fences at
columns 43, 54 and 65 to locate its ring puts it at (49, 20), alongside
the fence on the barrel side of the road. The other drone was farther up
the road. All coordinates below are estimates from the picture, on
floor 0. The two positions by the Meld are the least certain.

Checked the [tactical grid](../../tools/shapes/tactical_grid.py) and
[shot prediction](../../tools/bake/tile_pair.py) on the packages in
LWRExtended v1, v3, v5, v6 and v7. The v2 and v4 maps were byte-identical
to v1 and v3 respectively. All five distinct builds gave the same
answers for these positions. To repeat on a matching build, substitute each source
in the following command.

```text
mapmaker tactical pair <key> --from 61 25 0 --to 49 20 0 --both-directions --json
```

The road fence at (49, 20) gives low cover. It has no horizontal
sight bit at eye height. The barrel pallet at (53, 19) gives high
cover. Three lines enter its tile, even allowing for the leans the
shooter can use. At (61, 25) a direct ray clears the gap between
the taller bales without needing a lean. At (67, 23) the tile centres
are 18.25 tiles apart, outside the [ordinary sight map](../native/line-of-sight.md)
for a 27-metre viewer.

## Battle check

Used the [hidden lab procedure](../../tools/skills/game-test/SKILL.md)
with the lit revision 28 package, identical to the v7 map. Opened
`New_farm_map_complete` with the default lab squad and placed one
stationary drone with `DropDrone` at world (−2065, −529). Checked
the soldier and drone positions after reselection. The drone's body
was offset by 32 units along X, but its sight point stayed at
(49, 20, 1). The diagnostic reported ground height and `fly 0`.
Compared `Mutate LWRRampLOS all` with the Standard Shot screen.

| Shooter | Predicted direct sight | Battle |
| --- | --- | --- |
| Short bale (61, 25) | Clear | 27% Standard Shot at 13 tiles |
| Fence corner (54, 19) | Barrels | No target |
| Near the Meld (59, 18) | Barrels | No target |
| Second position by the Meld (60, 18) | Barrels | No target |
| Road control (55, 20) | Clear | 100% Standard Shot at 6 tiles |
| Selected soldier's position (67, 23) | Outside normal sight | No target |
| Horse trailer (60, 29) | Trailer | No target |

From the blocked positions near the fence, both the tile-height
trace and the trace at the units' actual heights hit
`XComDestructibleActor_1118`, the red barrel pallet. At the trailer both
hit the trailer itself, `XComLevelActor_5090`. The open shots
had clear traces and the soldier and drone each saw the other.
The percentages are for the lab soldier's shotgun. No shots were fired.

At (67, 23) both world traces cleared the geometry. The diagnostic
printed a distance of 17.9 tiles between the bodies and flagged the
pair as hidden by tile points. The soldier's visible enemy list
and the native sight map both missed the drone. The [tile reach
test](../../tools/bake/tile_sight.py) explains why this is consistent
with ordinary sight. The target is 18 columns and three rows away.
A 27-metre sight map only tests offsets up to 17 columns with a
horizontal distance below 18 tiles. Neither available lean closes
that gap. This does not test what a Strike Rifle with a valid
Squadsight spotter could do.

## What the warning tells us

In LWR 3.00.02 the Orbital Ray target selection in `RebalanceMutator`
checks which soldiers are eligible and makes a roll without requiring
a clear line to each one. The Forward Targeting stage can direct the
camera to an unseen drone. A bombardment warning alone cannot tell
us whether that soldier can shoot back.

The original save and exact pack version were unavailable. This check
isolated the intact map with a fresh squad. It did not reproduce the
channeling state, mission collectibles, loadouts, Squadsight spotters
or earlier actions. A save from the reported turn before anyone moves
would let us compare the hay soldier's sight list and Standard Shot
against the actual drone.
