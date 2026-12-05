# EXP-124: a covert extraction with an array and the operative's point moved (the EXALT missions plan, run R3)

Date: 5 December 2026. Status: **partly played, passed as far as it went** (a hidden run on the LWR 2.x lab copy,
stopped when the plan's runs were cut to three on LWR v3; array 4's reinforcements go into EXP-126). Plan: `private/plans/todo/exalt-missions-plan.md`,
section 10, run R3 (Part A: what a moved array and operative do before Parts C and F build on them).

## What is built (offline)

[exp124_project.py](../../tools/editor/examples/exp124_project.py) on URB_LiquorStore, its covert extraction the
project's only mission, built quick into a scratch store (project `00000000-0000-4000-8000-000000000124`, build
`URB_Liquor_X124`). The Build's copy of `URB_LiquorStore_CovExt` has two actors moved in place, nothing else:
- **array 4** (`XComRadarArrayActor_2`, its events Array4Hacked and Array4Proximity) five tiles along y, from
  (1200, -48) to (1200, 432), at its height (-32), on a block of three by three tiles with floor;
- **the operative's point** (`XComSpawnPoint_0`) from its roof (-336, 1584, 531) to the ground at (-528, 912, 1).
The base map's tile under the array is seeded and rebuilt at both places (the array's class footprint, F-329's
read).

## What to look at

A hidden run on the LWR 2.x lab copy, as EXP-123 played: Play in game of the project's covert extraction on a test
server started with `--dry-play --install <the lab copy>` and the scratch store's `--projects` and `--builds`.
1. **The operative** starts on the ground at (-528, 912), not on the roof.
2. **Array 4** stands at (1200, 432), on its floor, turned as before; nothing at (1200, -48), and that tile walkable.
3. **The hack of array 4** at its new place (if Long War switched it on; else note which three are on): "Hack in
   progress", then the result next turn; the objective counts it.
4. **Array 4's reinforcements** (set `SpawnArray4Reinforcements`) still come, at their own points, when the operative
   has been near the array and the script's turn allows (F-338: `killaliens 1` brings them sooner).
5. Anything odd: a crash, the objective missing, a hang.

## Result (5 December 2026)

A hidden run on the LWR 2.x lab copy, out folder `<lab>\hidden-runs\exp124-r3`, as EXP-123 played; stopped at turn 5
when the plan's runs were cut.

1. **The operative's start:** passed. He started on the ground at (-528, 912) in the alley by array 2
   (`operative_start.png`).
2. **Array 4 at its new place:** passed. Read at (1199, 431, -32), standing in the parking lot with its objective marker
   (`array4_new.png`); the burning crater at its old place is the map's dressing. The operative walked onto the old
   tile ("stands on").
3. **The hack of array 4:** passed. Long War switched on arrays 4, 3 and 2; at turn 2 the operative near array 4's new
   place fired `SpawnArray4Reinforcements` (its proximity), the click gave "Hack in progress", and at turn 3 "Array
   Hacked: Data Acquired" (`hack_array4.png`).
4. **Array 4's reinforcements:** not reached. Its set started at turn 2; by F-338 its wave comes later on the script's
   turns, and none had come by turn 5. EXP-126 takes it.
5. **The win:** not reached.

What was not reached is played in [EXP-126](EXP-126-covert-extraction-combined.md), one session on the LWR v3 lab copy among the mission's other edits.
