# EXP-140. EXALT cleanup in the game on one shared map

11 December 2026 · LWR v3 lab copy, beta 27 · Quick Builds · F-381

[EXP-139](EXP-139-original-exalt-cleanup.md) changed the tag of three emitters by hand on a scratch map.
This time the editor and the Build made the changes. No mission script was changed to do the cleanup.

## Set-up

Use Fast Food (`URB_FastFood`) with its abduction record and both EXALT missions added. Place both
donors' landings, objectives and waves. Choose **Game rules**, then **Keep** on the body `KAsset_95`
and webbing `Emitter_230` near (130, 1016). Leave `KAsset_96` and `Emitter_231` near (-164, 282) on
Auto. All three records use one map package, the usual intro and the applicable mission streams.
Read back the built map's listed actors. Six had `FogPod`, 78 had `deleteme` (including the original
landing), and the two protected actors had `MapWorkshopKept`.

Stage each record separately through Play in game on a scratch server with the lab copy selected.
Play it with [hidden_game.py](../../tools/lab/hidden_game.py). Check the mission objectives and read
back the map actors by full package and actor name. Check an emitter's `bHidden` as well as the
picture. The action shuts the emitter down and the actor can remain in the level. Check the pod at
(229, −1200), its green vapour and the nearby independent steam. The steam is a useful control since
it stands closer to the pod than the vapour does.

## Same Build in three missions

| Check | Data recovery | Abduction | Covert extraction |
| --- | --- | --- | --- |
| Mission at the start | Hold the area | Neutralise hostiles, Meld | Retrieve data from arrays |
| Map's pods `XComLevelActor_0`, `_14`, `_16` | Absent | Present | Absent |
| Vapour `Emitter_98`, `_97`, `_96` respectively | Hidden | Visible | Hidden |
| Nearby steam `Emitter_22` | Visible | Visible | Visible |
| Protected body and webbing | Present | Present | Present |
| Body and webbing on Auto | Body absent, webbing hidden | Both present | Body absent, webbing hidden |

In the abduction picture an intact pod gave off green vapour in the car park. In both EXALT
pictures only the crater and its unrelated effects remained there. In extraction a level actor also
named `XComLevelActor_0` belonged to the mission level at its landing, not to the map.

In data recovery the operative teleported onto the former pod site near (−1296, 144). The cursor there
read `PathActionEmpty` true and the unit had no cover (value and flags both zero). The data recovery
quicksave loaded with the objectives intact, the three pods still gone, and the same hidden flags for
vapour, steam and webbing as before.

## A saved choice on one pod

Opened a separate copy of the older project (schema 18). It started on **Keep dressing**. Changed to
**Game rules** and picked **Keep** for just `XComLevelActor_0`. Saved, reopened, checked the preview
on extraction and made another quick Build. The built pod had `MapWorkshopKept`, its vapour retained
`Emitter` and the other two vapours had `FogPod`. In covert extraction the kept pod stood next to
an array with its green vapour visible. The other two pods were absent and their vapours hidden.

The operative then took an ordinary one-tile move from (240, −1296) onto the former site of pod
`XComLevelActor_16`. The game logged a short move, and the unit's location twice read (239, −1201)
at ground height. The picture showed the operative standing in the empty crater.

A full Build of this second project was also read back offline. All four package hashes matched the
manifest. Its three record lines and world data container matched the quick Build, and its three pods
and four checked emitters had the same tags. The map contained 24 relit components. The full Build
was not played.

## Limits

The check covers Fast Food and the two donor missions on the lab copy. The map still shares its
initial tiles and baked lighting. A successful pod removal does not establish the behaviour of every
solid object, every spawn before the rebuild, or the lighting of a full bake. The runs checked selected
bodies and effects. They did not count the removal of every decal.
