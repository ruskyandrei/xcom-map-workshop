### Export 54: a mission level's EXALT parts

The export reads what the EXALT missions plan builds on (`private/plans/todo/exalt-missions-plan.md`, section 5),
in [mission_metadata.py](../../tools/viewer/mission_metadata.py) and [export.py](../../tools/viewer/export.py):
- a hold area's turns to capture, its place in the order and the event it sends when the first alien enters, and an
  array's hacked and nearby events, as `values` (a value the actor doesn't save is its class's); a covert
  extraction's array also carries its number (`array`: the N of its `Array<N>Hacked`, which ties it to its
  reinforcement set `SpawnArray<N>Reinforcements`; a data recovery's arrays all send `RadarArrayUsed`);
- the `evac` group: the floor marker, the point over it and the icon's emitter that the mission's script holds by its
  evac variables (`pisEvacWaypoint`, `pisEvac`, `pisEvacWaypointIcon`), and the trigger volumes whose box holds the
  marker (roles marker, point, icon, trigger);
- each mission level's wave sets (`streams[<level>].waveSets`: the event that starts each set and the one that
  stops it, its waves' turns and their groups' destination and origin points) and its own landings
  (`streams[<level>].landings`, read as the map's are; an empty landing prefab left out).

Checked: [test_streams.py](../../tools/viewer/tests/test_streams.py) on Police Station's data recovery (its evac,
the two hold areas' turns 3 and 2 and order 0 and 1, the arrays' events, the two wave sets, its own landing) and
[test_spawn_metadata.py](../../tools/viewer/tests/test_spawn_metadata.py) on Liquor Store's covert extraction (the
evac's six parts with its three trigger volumes, the arrays numbered 1 to 4, a wave set for each array); the viewer
suite. Nothing on the page uses the new parts yet.
