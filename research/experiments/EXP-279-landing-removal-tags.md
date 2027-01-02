# EXP-279 · Keeping the Low Friends EVAC frame in the story mission

2 January 2027 · LWR 3.01.00 · KB-238 · [F-1091](../findings-register.md#map-making)

## Package checks

Start with the original `DLC1_1_LowFriends` landing. Its ten parts include
one frame with tag `None` and nine actors tagged `deleteme`. The stock story
stream removes the latter on load. Adding EXALT used to put the same tag
on the frame. Keep the nine tags and give only the frame
`deleteme_MapWorkshopLanding`. Add a removal of that tag in each added
EXALT stream, leaving the original story script intact.

A fresh Quick Build kept Abduction and the story mission and added Data
Recovery and Covert Extraction. The compile reported no errors, warnings or
omissions. Read back the compressed packages with
[landing_metadata](../../tools/viewer/scene_metadata.py) and
[chain_tags](../../tools/bake/landing_removals.py). The frame alone carried
the new tag. Both copied levels removed it along with `deleteme` and
`FogPod`. The original story still removed only `deleteme`.

## Battle checks

Use disposable copies of an affected pack variant to isolate the tag change
from any differences between Workshop versions. Apply the compiler's tag to
the existing frame with [retag](../../tools/bake/native_spawns.py) and add
the removal to the two copied mission levels with
[stream_copy](../../tools/bake/stream_copy.py). Stage each mission separately
in the marked lab with the variant's landing settings. On turn one lift
the fog and look at the road near (−1489, −721, 0).

| Mission | Evidence |
| --- | --- |
| Original affected story | The objective floated over the road without a blue perimeter. The level actor list lacked `XComLevelActor_105`. |
| Corrected story | The blue perimeter appeared under the same waypoint. The landing mutator found the frame and the actor read back visible. The missing landing objects warning persisted because the dropship volume was still absent. |
| Corrected Data Recovery | The road had no second perimeter. The squad stood inside the blue frame between the lions near (−1392, 3792, 96). The copied level's `XComLevelActor_5` was visible. |

All three sessions exited normally. The configuration, saves, staged packages,
packs and temporary libraries matched their pre-run inventories. These checks
covered the initial display. They did not replay the escort to completion or
load an existing battle save. Covert Extraction was checked offline only.

## Other maps

Read the EW and LWR map lists, 96 distinct base packages and 148 streamed
packages. For each of the 146 usable landings from
[own_landings](../../tools/viewer/spawns.py), include its associated grounded
ship when present. Compare [landing_tags](../../tools/editor/stream_edits.py)
before and after the fix with both added missions, assuming all parts retained.
Intersect the resulting tags with each stock level's untargeted
`SeqAct_RemoveActor` tags from [the mission reader](../../tools/upk/audit_missions.py).

The fix changed the proposed tags of 21 of 2,066 distinct parts. Every stock
mission kept the same removal set as on its original map. Both added levels
would remove all the original landing parts. Only Low Friends changed a
frame. The other differences concern ships when a project keeps them visible.

| Stock layout | Parts previously exposed to extra removal |
| --- | --- |
| `URB_CommercialAlley`, `URB_PierA`, `URB_ResearchOutpost` | Grounded ship mesh, point, sound, emitter and dust on each |
| `URB_OfficePaper_EWI` | Mesh, point, sound and emitter |
| `URB_PoliceStation` | Dust only |

Separately, 109 installed pack maps supplied 254 mission records and 196
distinct named streams. Of 56 records that remove a base frame, 54 supplied
a replacement landing frame. Research Outpost Rescue supplied a separate
`Drop_Zone` mesh. Only the Low Friends story lost its outline. This was a
package comparison for this removal rule, not a playthrough of every map.
