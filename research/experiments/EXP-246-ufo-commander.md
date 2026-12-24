# EXP-246 · Which building gets the UFO command pod

24 December 2026 · LWR 3.00.01 · F-1059

## Method

Read the persistent level's listed building volumes in the original packages
and after a quick rebuild of the same project revisions. Compare their
`IsUfo` flags and boxes with the projects. The base maps were
`LLrgScout_CreepyForest` and `LAbductor_FarmOutskirts`. The latter's
original ship was removed. It still appears in a global object query but
is absent from the level actor list and the spawn search.

Use the [lab commander setup](../../tools/skills/game-test/SKILL.md) with
the first landing on each map. Confirm the mission and ship type and
read all the mutator's search origins. On turn one, before moving, find
the sole commander marker and the command pod that refers to it. Read
both live Outsiders separately. The positions below are rounded world XY.
These are fresh test encounters. The random draws differ between runs.

## Landed Large Scout

The ship covers X 960 to 4320 and Y 1152 to 4512. The storage shed covers
X 4896 to 5472 and Y 192 to 768. The original package flagged the ship
and all eight added buildings. The standard test without a commander
left the marker at (5327, 527) in the shed.

With the command pod present, the game accepted (2831, 2639) inside
the ship, continued through the other flagged buildings and ended at
(5327, 431) in the shed. The roof rule used the real ship.

| Build | Active UFO volumes | Commander marker | First Outsider | Second Outsider |
| --- | ---: | --- | --- | --- |
| Original | 9 | 5327, 431 | 5359, 431 | 5359, 527 |
| Rebuilt | 1 | 2927, 3503 | 2959, 3503 | 2923, 3599 |

The crash variant had the same eight extra flags. Only the ship retained
the flag on rebuild. That variant was checked offline.

## Crashed Small Scout

The ship covers X −6048 to −4032 and Y −96 to 1920. In the original
package the farmhouse also carried the flag. The search considered the
farmhouse first, then finished on the ship. The separate roof and
Outsider movement rule used the 13 × 17 farmhouse. After rebuilding,
the search and the rule both used the 21 × 21 Scout.

| Build | Active UFO volumes | Commander marker | First Outsider | Second Outsider |
| --- | ---: | --- | --- | --- |
| Original | 2 | −5233, 911 | −5201, 911 | −5201, 1007 |
| Rebuilt | 1 | −4753, 623 | −4721, 623 | −4721, 719 |

The normal search placed both Outsiders inside the Scout in both runs.
The map's original commander marker at (−3792, 1104, 8) is 240 units
east of the ship. A successful search replaces it. The new
`commander-outside-ufo` check identified this separate fallback risk.

## Controlled fallback

In the isolated lab only, raise the spawn mutator's player exclusion
distance from 29 to 250 to prevent a random placement. Check the live
value and the explicit failure to generate a point in both logs. This
also prevents ordinary pod randomization. Both builds here already have
the correct ship flags. The second uses a later project revision with
the same ship and moves only the commander marker relative to that revision.

| Fallback | Live marker | First Outsider | Second Outsider |
| --- | --- | --- | --- |
| Original | −3793, 1103 | −3761, 1103 | −3761, 1199 |
| Interior | −4849, 1199 | −4817, 1199 | −4817, 1295 |

The command pod referred to the retained marker in both battles. The
interior marker was placed at (−4848, 1200, 72). The built ground tile
(20, 38, 0) was a destination with eight ordinary links. The game settled
the marker on its floor at Z 11.05. Both Outsiders started inside.
This establishes the consequence of a failed search. The failure rate
under normal conditions remains unknown.

## Interpretation

The random search in `XComPodSpawnMutator.GenerateCommanderSpawnPt`
tries each active UFO building. A successful candidate ends that building's
search. A later building can replace it. Failure on the final building
retains the original commander point. The first successful log line
alone cannot establish where the aliens started. Check each live pawn
before movement. The place where a player first encounters the pod on
a later turn cannot establish its starting position either.
