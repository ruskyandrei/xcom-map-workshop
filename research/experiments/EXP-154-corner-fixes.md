# EXP-154 · Restoring the remaining wall and Scout leans

14 December 2026 · [F-397](../findings-register.md) · Follow-up to the
[corner scan](EXP-153-corner-scan.md) · Offline Quick Builds

## How to repeat the check

Build each saved revision. Run `mapmaker cover why <key> <i> <j> <level>` on each standing
tile below. Use the first line's hexadecimal cover value and the side bits in the
[cover audit](../../tools/mapmaking/skill/references/cover-audit.md). The table uses
zero-based tiles. Each step-out is from the adjacent tile at the viewer's eye height.
Compare the six target eye tiles straight ahead of that step-out with the previous build,
using the [sight rule](../native/line-of-sight.md) and an empty lane. Count a tile only
when the low byte of its viewer word is nonzero. Check the stored flags against
[the direction test](../../tools/bake/tile_rule.py) on the built pieces.

| Project | Standing tile | Step toward | Cover before → after | Visible before → after |
| --- | --- | --- | --- | --- |
| Atrium Mall | (20,13,9) | +Y | 8 → 8008 | 1 → 6 |
| Atrium Mall | (23,13,9) | +Y | 4 → 404 | 1 → 6 |
| Atrium Mall | (11,52,9) | −Y | 8 → 808 | 0 → 6 |
| Atrium Mall | (14,52,9) | −Y | 4 → 4004 | 1 → 6 |
| Whiteout Office Park | (9,23,6) | −Y | 4 → 4004 | 1 → 6 |
| Whiteout Office Park | (9,27,6) | +Y | 4 → 404 | 1 → 6 |
| Whiteout Office Park | (11,42,9) | −Y | 4 → 4004 | 1 → 6 |
| Whiteout Office Park | (11,48,9) | +Y | 4004 → 4404 | 1 → 6 |
| Forest Railway | (42,19,1) | −X | 1 → 1001 | 0 → 6 |
| Forest Railway Crash | (42,19,1) | +X and −X | 1 → 1101 | 0 → 6 each |
| Forest Railway Crash | (27,19,1) | +X | 1 → 101 | 0 → 6 |
| Forest Railway Crash | (27,20,1) | +X | 2 → 2002 | 1 → 6 |
| Red Cut Quarry | (25,24,1) | +Y | 8 → 8008 | 1 → 6 |
| Red Cut Quarry | (26,24,1) | +Y | 4 → 404 | 1 → 6 |

## Walls

Trim just the ends projecting past the adjoining walls, keeping the door openings and
the positions of all the adjoining pieces. On Atrium Mall take six units off the Y 1716
ends of copies 607 and 609, eight off the Y −1908 ends of 613 and 615. On Whiteout take
six off the negative Y ends and eight off the positive Y ends of 173 and 102. The end
of each altered wall still touches the adjoining wall over 16 or 18 units of its
24-unit thickness. Both builds retained all static flags, floor coordinates, interaction
records and movement links. Only the eight intended step-out flags changed.

Whiteout began at schema 18. Opening and saving a scratch copy through the editor's
[document session](../../tools/viewer/web/document_session.js) changed only the schema
version to 20 when compared with the intended edits.

## Railway Scout

The two outside edges of the same curved corner catch the forward probes on the crash.
A first trial narrowed that corner by 5% around the column. This restored the requested
leans but lost the floor and three outgoing links at (40,22,1) and a diagonal lean
at (39,21,1). Reject that trial.

In both projects keep the original actor as the source. Move the corner
(`XComDestructibleActor_80`) 3.66 units toward +X, turn it by 300 Unreal rotation units
and multiply its local Y size by 0.954. On crash only, move the interior wing panel
(`XComDestructibleActor_84`) five units toward −X. These are edits to the two projects.
The original game map is unchanged.

The compiler warns of a potential cover gap at the +X edge of the rotated bounds.
Compare the whole cover store and the floor flags. No tile lost cover, a floor or
a link. The landed package kept the same movement graph. The crash gained two links.
Five upper tiles on crash changed sight flags. Recomputing the blocking checks from
the original collision produced the new flags at all five. The floor at (44,19,5)
similarly went from 321.57 to 328.94, the height obtained from the old collision too.
The rebuilt area reaches old data left around the wreck. Cross-sections through the
drawn triangles at Z 169 retained the original joins to the column and wing pieces.

## Quarry Scout

Move corner copy 24 on the landed ship six units toward −Y. This clears the probes
from both sides of the column. At Z 360 the drawn corner still intersects the same
two wing panels and the column. All static flags and floor positions stayed the same.
One movement link was added. The crash layout did not have these two cases.

## Saved projects and limits

The active revisions are Atrium Mall 43, Whiteout Office Park 26, Forest Railway 25,
Forest Railway Crash 17 and Red Cut Quarry 3. Each was checked against the corresponding
Quick Build input except for the new revision and timestamp. The old revision was
verified in each project's backup. No pieces were omitted. The 15 sides on 14 tiles
went from 10 to 90 visible target samples out of 90. No other cover flag changed,
no floor or movement link was lost, and interaction records matched.

The checks use static packages and intact geometry. The sampled mesh sections cannot
establish the appearance at every height or after damage. No installed map or map pack
was replaced. A fresh battle after rebuilding is still needed to check the leans,
lighting and destruction in play.
