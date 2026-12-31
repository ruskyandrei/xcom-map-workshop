# EXP-269 · Fitting the Snow Outpost boulder to its cover block

31 December 2026 · Enemy Within with LWR 3 · F-1082 · KB-233

## The change

[EXP-268](EXP-268-snow-river-cover.md) found a soldier standing high
and exposed on (48, 16, 0) in both variants. The map and the tactical
save already gave that stop high cover. The other five river rocks gave
the expected shield on their tested sides in the crash battle.

Change only `XComDestructibleActor_157_copy1466` at (48, 17, 0) in
each project. Turn the rock from about −34° to 0°, scale its two local
horizontal axes to 0.84 and keep the vertical scale at 1. The collision
centre is offset from the pivot by (48, −48) before scaling. Move the
pivot from (4739.95, −1804.88, 61.99) to (4711.68, −1831.68, 61.99).
This centres the collision on the existing 96 × 96 high block at
(4752, −1872). Leave the block, break-together group, riverbed, splash
and other placements unchanged.

## Full builds

Compare landed revision 23 and crash revision 24 with the previous
full builds, revisions 22 and 23 respectively. Use
`mapmaker cover why <key> 48 16 0 48 18 0 47 17 0 49 17 0 --hits --json`
on each matching build. The [tile report](../../tools/mapmaking/cover_checks.py)
rounds the distances in world units. The cover sweep always met the block.
The engine sweep used to meet the rock first. It now reaches the block
about one unit before the rock on every side.

| Soldier tile | Toward rock | Old rock hit | Block hit | New rock hit | Cover flags |
| --- | --- | ---: | ---: | ---: | --- |
| (48, 16, 0) | +Y | 30 | 48 | 49 | 0x1101 |
| (48, 18, 0) | −Y | 24 | 46 | 47 | 0x2202 |
| (47, 17, 0) | +X | 28 | 48 | 49 | 0x8808 |
| (49, 17, 0) | −X | 26 | 46 | 47 | 0x4404 |

Both builds kept all floor positions, static flags and cover words.
Each gained eight ordinary incoming links, two diagonal approaches
to each stop. Neither lost a link. The cover audit raised no new errors
or warnings. Its existing short or misplaced blocks elsewhere remain
outside this check. The audit alone missed the original loss on arrival.

## Walks in battle

Load each full build separately in the marked LWR 3 lab with a test
squad and no aliens. Compare the turn-one saves with those in EXP-268.
The same eight extra approach links survived in each battle. All four
positions kept their cover words and flat floor at Z 3.

For each side, place a different soldier on the approach tile, reselect
and order a normal one-tile walk. Read the selected soldier's location,
`m_bInCover`, `m_iCurrentCoverValue` and `CurrentCoverPointFlags` before
switching. Check the cyan shield on the unit flag. The grey number can
include other bonuses.

On the reported walk from (48, 15, 0) to (48, 16, 0), the selected
soldier's Z fell from 129.16 to 70.19 on the landed map and from 129.14
to 70.18 on the crash map. Both gained full cover toward +Y, from zero
to 50. The change tested the combined fit of the rock. It does not
establish a universal clearance threshold or isolate rotation from size.

| Side | From | Stop | Landed cover | Crash cover |
| --- | --- | --- | ---: | ---: |
| South | (48, 15) | (48, 16) | 50 | 50 |
| North | (48, 19) | (48, 18) | 50 | 50 |
| West | (46, 17) | (47, 17) | 50 | 50 |
| East | (50, 17) | (49, 17) | 50 | 50 |

All eight moves ended on level zero with a full cyan shield, cover true
and the directional word in the first table. Unit Z ranged from 70.17
to 70.21. The lab loaded the packages matching each build manifest and
returned to the same file hashes after each battle. This checks an intact
rock in fresh battles. Existing tactical saves and released packs were
left alone.
