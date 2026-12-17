# EXP-175 · Custom New map dimensions and mission selection

17 December 2026 · [F-419](../findings-register.md)

## What to check

Use disposable project, cache, source and output folders with the installed game files.
The [New map tests](../../tools/viewer/tests/test_new_map.py) check the generated package,
its floor owners, cursor volumes, landing and reopening. The [workspace test](../../tools/mapmaking/tests/test_blank_workspace.py)
also exercises a generator, a Quick Build and transfer to another editor.

- Create a 47 × 53 × 14 map. Its 36 ground pieces include partial rows at the edges.
  Generate a copy at 39 × 49 × 11 with Abduction and Terror. The build includes both
  independent records and the saved starting dimensions stay 47 × 53 × 14.
- In [the browser check](../../tools/viewer/tests/browser_new_map.py), start from a preset,
  try fractions, enter the custom dimensions, remove Abduction, select Terror and undo.
  Look for the EXALT placement counts and the explanations beside the unavailable missions.
  Shrink past a landing, check the warning and undo. Drag all three handles inward, reset
  and undo the reset. Add Terror alongside Abduction. Save a copy and reopen. Check both
  missions, the edited dimensions, the starting recipe and the unchanged landing.
- For an existing-project control, start from a copy of the baked project in
  [EXP-174](EXP-174-relay-yard-campaign.md). Keep its 32 placements and two landing zones.
  Set the grid to 60 × 58 × 9 and select only Terror. Quick Build reported the original
  63 × 63 × 12 dimensions and the requested new dimensions, one Terror record and no omitted edits.

## Package checks

The smallest starter cases were 5 × 8 × 3 and 8 × 5 × 3. Both fitted six soldier starts
and the evacuation area. The shallow one used a west-facing landing. A 256 × 256 × 30
starter also exported successfully. Regenerating the original 63 × 63 × 12 source gave
the same package digest. These checks do not establish playable size limits.

| Source | Edited grid | Build | Floor tiles | Ground pieces owning tiles | Cursor storeys |
| --- | --- | --- | ---: | ---: | ---: |
| 8 × 5 × 3 | 28 × 19 × 9 | Quick | 532 | 12 | 3 |
| 47 × 53 × 14 | 30 × 58 × 6 | Baked | 1,740 | 28 | 2 |
| 47 × 53 × 14 | 49 × 54 × 12 | Quick | 2,646 | 36 | 4 |
| 47 × 53 × 4 | 43 × 54 × 6 | Quick | 2,322 | 30 | 2 |

Every floor tile named a live ground piece. The baked result kept separate shadow areas
on the ground pieces. A smaller grid can leave original scenery beyond the play area.
All checks here were offline or in the editor. No new mission type was played in game.
[EXP-174](EXP-174-relay-yard-campaign.md) remains the campaign check for Abduction.
