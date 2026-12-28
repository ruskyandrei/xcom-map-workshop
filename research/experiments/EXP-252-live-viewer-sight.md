# EXP-252 · A firing origin and a live visibility update

28 December 2026 · EW with LWR 3.00.02 · F-1065

## Question

[EXP-251](EXP-251-native-sight.md) changed selected sight flags in temporary
packages. Can the same effect be obtained in a running battle? Does changing
the observer's record alone suffice, and does the result survive movement?

Used the [hidden game procedure](../../tools/skills/game-test/SKILL.md)
with a private game-thread diagnostic. The original game executable stayed
in place throughout. The tests used normal fog, two test soldiers and one
Sectoid. Two interventions were compared.

* For an individual pair, use the actual support heights and trace at
  +80, +96 and +112 with the game's type-4 collision in both directions.
  When all six agree, change the default origin bit on the relevant
  eye tile with the native viewer writer. Preserve other origins. Refresh
  visibility once. Keep the entire terrain store unchanged.
* Separately, apply the selected sight faces from EXP-251 to the loaded
  terrain. The tests check the geometry first, enqueue the affected
  observers, and can restore the original words and queue them again.

These are probes at known locations. They do not automatically choose
faces for a map or replace the [native tile walk](../native/line-of-sight.md).
The supplied game executable, map files and lab setup were restored or
verified unchanged between runs.

## Snow Outpost

Used the original v5 package with normal rebuilds. A preliminary limit
of 24 viewer records stopped the first diagnostic before any edit. There
were 84 entries. The next run checked the matching viewer tables and
limited work to the test positions. More than one viewer can occupy the
same tile during movement. An ambiguous tile alone does not identify
the shooter.

With the soldier at (57,68,2) and alien at (61,68,5), both enemy lists
were empty. Each viewer had 0xFF00 on the other's eye tile. Their
support heights were 171.605 and 320.000. All six physical rays cleared.

| Change | Native evidence | Standard Shot |
|---|---|---|
| Original | 0xFF00 both ways | No target |
| Viewer records only, in place | 0xFF01 both ways, both lists acquired the other | 100% hit / 56% crit |
| Four sight faces, move away and back | Mutual sight | 100% / 56% |
| Four faces, swap units | Mutual sight | 100% / 63% |
| Four faces, from (58,68,3) down to (57,68,2) | Mutual sight | 100% / 77% |
| Original faces restored, original positions | Both lists empty | No target |

The open pair remained 100% / 55%. Under the landing all six traces
hit, both units lost sight and the target remained hidden.

## Reaction fire

Reapplied the terrain changes. The Sectoid saw one soldier on its
ordinary enemy turn and went on overwatch at turn end. The uphill
two-tile order from (57,68,2) to (59,68,4) priced one reaction. This
time the same order was confirmed. The game interrupted the soldier
near the intermediate step, recorded one Sectoid Standard Shot as
Reaction Fire at 83% hit chance, reported a miss and completed the
two-tile move. This establishes an executed reaction with those inputs.
Whether an unmodified watcher would see the mover at some intermediate
point remains open.

## Commercial Alley EWI

Kept the original base map and reused the ungraded control stream
of EXP-251. The live floor heights were −16 and 0 at (5,51,0) and
(6,43,1). The shooter already had 0xFF01 at the alien's eye. The
Sectoid's reverse entry at (5,51,1) was 0xFF00. Changing only that
entry to 0xFF01 and asking the game to refresh visibility made both
enemy lists agree without a move or selection change. Full cover
−50 disappeared and Flanking +50 appeared. The 26% / 0% shot became
76% / 50% with the same shield flag 2. A normal recalculation from
unchanged terrain restored 0xFF00 and the 26% / 0% shot in place.

This means a change after the native calculation can affect the
gameplay result, but it lasts only until the next recalculation.
An earlier disclosure, an activation or a missed movement sample
may already have happened by then.

Separately, changing the two loaded planter sight bits and recomputing
restored the flank on a fresh move back to the two tiles. The current
and hypothetical position checks both identified the soldier's own
tile as the flanking origin. Restoring the original terrain brought
back the full cover penalty.

## Roof edge control

The extra UP flag at (17,10,5) from EXP-251 closed the shot through
solid roof trim. It also blocked the previously predicted nearby line
from (14,5,1) to (18,12,6). Both entries then read 0xFF00 even though
all six live sight traces cleared. Restoring the old face and recreating
the same pair restored mutual sight and a 53% hit / 50% crit shot.
Neither unit had cover. This confirms one pair from the offline
side-effect survey in a battle. Correcting a single observed line
and changing a face shared with other lines have different consequences.

The restored trim shot was 100% hit / 51% crit despite six physical
hits on the obstruction. Keeping the original faces and removing just
the shooter's default bit for (18,11,7) changed 0xFF01 to 0xFF00.
Both units then lost sight of the other and there was no target.
A native recalculation returned the word to 0xFF01.
