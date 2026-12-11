# EXP-139. Letting both EXALT missions clean up a shared map

11 December 2026, offline. F-380. [EXP-138](EXP-138-mission-map-edits.md) selected actors for data
recovery alone. Can the game's **unchanged** actions select both the fog pods and the vapour for
**both** EXALT kinds, along with the other dressing a map marks for removal?

## What Enemy Within does

- Compared the 326 bytes of the `SeqAct_RemoveActor.Activated` export in the stock `XComGame.upk` from
  Long War's installer backup with the LWR 2.x and v3 lab copies. All three were identical (SHA-256
  begins `6710c9b0f973`). The [earlier script read](../exalt-missions-reads.md) explains the action.
  With no target it checks actor tags across the world. It shuts down emitters, force-destroys KAssets
  and hides and attempts to destroy other matches.
- Read the ten data recovery and ten extraction levels named by the backed-up Enemy Within
  `DefaultMaps.ini`. Their files matched between the two lab copies. In each, [Script](../../tools/upk/audit_missions.py)
  found tag-based removals reachable from level load, with no direct or linked target. They take
  `FogPod` and `deleteme` (Portent uses `EXT_deleteme` for the latter). Gas Station has an extra
  `XComAlienPod_Abduction` action. A donor brings only the actions in its own level.
- A second pass matters. In stock, 2.x and v3, `XGBattle_SPCovertOpsExtraction.InitRadarArrays` also
  collects level actors tagged `FogPod` and calls Destroy on them. It runs as the battle enters Running
  on a fresh start. Data recovery inherits this from the extraction class. That loop only takes
  `XComLevelActor` actors. The level's action is what can shut down a separate emitter.
- Read each listed emitter's particle component template and effective tag including its archetype.
  Trainyard tags all 20 alien vapour emitters `FogPod`. Gas Station tags eight that way and seven
  `Emitter`. Fast Food, an abduction map, tags all three `Emitter`. A pod's tag is independent of
  the tags on its effects. Even the original maps vary.

## One shared Fast Food map

Used the three-record Fast Food case from EXP-138. On a temporary quick Build from the v3 lab copy,
left out only `retag.keep` from the native edit in memory, keeping the donor landing handling in
[stream_edits.py](../../tools/editor/stream_edits.py). On a scratch copy of the built map used
[retag](../../tools/bake/native_spawns.py) to set `Emitter_96`, `_97` and `_98` to `FogPod`.
Read back the map and each level on the three records. Only those three map actors changed tags in
this last step. The removal actions in the built donor levels still used their original tags.

| Map actors matched by the levels' on-load removals | Abduction | Data recovery | Covert extraction |
| --- | ---: | ---: | ---: |
| Fog pods and their three vapour emitters | 0 | 6 | 6 |
| Dressing tagged `deleteme` (30 decals, 20 bodies, 20 webbing effects) | 0 | 70 | 70 |
| The map's landing actors tagged `deleteme` | 0 | 10 | 10 |
| Nearby steam (`Emitter_22`) | 0 | 0 | 0 |

The two EXALT records each matched the same 86 map actors. The map's world data container was unchanged
by the three tag edits. The three records use one persistent map with their usual streams.

## Limits

These are file checks. No build was installed or played. Check actual removal, vapour shutdown, collision,
cover, both landings and a save/load against the abduction control. A general solution must account for
copied actors (F-373), maps that use a different landing and effects unrelated to the pods. Review the
targets on each map before treating every tagged prop as disposable. Existing projects may rely on
the editor keeping these actors (F-343).
