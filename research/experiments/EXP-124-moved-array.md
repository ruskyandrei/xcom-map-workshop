# EXP-124: a covert extraction with an array and the operative's point moved (the EXALT missions plan, run R3)

Date: 5 December 2026. Status: **prepared for a hidden run**. Plan: `private/plans/todo/exalt-missions-plan.md`,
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

## Result

Not run yet. Folded into [EXP-126](EXP-126-covert-extraction-combined.md) (5 December 2026): its one session on the LWR
v3 lab copy moves array 4 and the operative's point by this run's rule, among the covert extraction's other edits.
