# EXP-272 · The broken Scout door at Forest Railway

1 January 2027 · Enemy Within with LWR 3.01.00 · F-1087 · KB-236

## The missing floor

The tactical save identifies `Forest_railway_crash` and the Small Scout.
The south opening faces the low riverbank behind the power source. Compare
the three columns X 34–36 at level 1, from Y 4 outside to Y 6 inside.
These are zero-based tile coordinates. The centre column is at world
X −1393. The three rows are at Y −817, −721 and −625.

Read the static store and the outgoing links at all nine positions with
[save_tiles.py](../../tools/lab/save_tiles.py). In the report save the
outside floor is at Z 66.06 and the inside floor at 75.05. All three
middle tiles lack a floor and none has a ground link to either side.
The jump from (35, 4, 1) to (35, 5, 4) goes onto the roof. Ordinary
links still lead around the broken corner via (40, 4, 1), (40, 8, 1)
and (39, 8, 1). That route ignores units and remaining movement.

Revision 18 starts `XComDestructibleActor_100` destroyed. At all three
tile centres the [floor trace](../../tools/bake/tile_build.py) hits
`SSWingDoorRev_B_Destro` at Z 78.82 but skips it because the actor has
`bPathColliding` off. The next surface, `XComLevelActor_633`, is at Z 0,
a level below the crossing. In the stock `CSmallScout_Badlands` the
same mesh on `XComLevelActor_391` supports the crossing.

## One change on a separate copy

Keep the destroyed state and enable **Floor** on the door. The
[flags operation](../../tools/mapmaking/change_ops.py) produces just
this change to the project.

```json
{"op":"flags","target":"base:XComDestructibleActor_100","flags":{"floor":true}}
```

Compare the original build with a Quick Build of the copy. The package
gains exactly the three floor tiles and loses none. The two outer sill
tiles gain cover. In the [tactical queries](../../tools/shapes/tactical_queries.py)
each middle tile changes from `no-floor` to `stop`. Use the predicted
route through that tile in both directions. All six routes now cost
1 + 1. The package still lacks some incoming links before the battle
rebuild, so check the running game's graph too.

In a fresh lab battle the turn-one quicksave has all 12 directed
links between consecutive rows across the three columns. Each is an
ordinary step of cost 1. All three thresholds are at Z 78.82.

After saving, remove the nearby pod with zero world damage and place a
soldier outside for setup. Reselect the soldier and issue separate walking
orders to the centre sill and then inside. Both orders moved one tile.
The soldier's Z rose from 133.22 to 145.98 and settled at 142.20 inside.
The picture shows the soldier standing in the gap. On turn two the
same soldier walked back onto the sill and outside, returning to
Z 145.98 and 133.22. The four moves used `XGAbility_Move` and the
logged path lengths were 98–102 world units for a 96-unit tile.
Only the centre lane was walked. The other two have saved links.
No existing campaign was loaded or tested for repair.

## Workspace check

Fetch the original project and upgrade only the workspace copy. The
upgrade changed the schema and exporter versions. Applying the flags
operation with `mapmaker patch apply` then changed one override. The
Quick Build produced a byte-identical map to the lab candidate.
The centre tile and predicted routes in both directions agreed with
the [crash checks](../../tools/mapmaking/skill/references/missions.md#crashed-ufos).
The visual comparison stopped on the old baseline schema (F-1088).
The compile comparison with `--no-pictures` found no new warnings or errors.
Choosing the upgraded snapshot with `--against` also produced both
comparison views. Only the door was marked. The geometry stayed in place.
