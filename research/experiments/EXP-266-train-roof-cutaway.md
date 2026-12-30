# EXP-266 · Floor lists and train roof visibility

30 December 2026 · LWR 3.00.02 · F-1080

## Setup

An edit of `DLC1_2_CnfndLight` has a second engine on the other track,
turned half a turn. Its roof spans Z 203.83 to 267.82, the same as the
source roof to two decimal places. Both stand in `XComBuildingVolume_2`.
Build two quick variants of the same project, changing only its building
record. Read each packaged map with [the building survey](../../tools/bake/buildings.py)
and [the floor check](../../tools/mapmaking/build_checks.py).

| Building edit | Engine roofs | Carriage roofs and rooftop cover | Light bars |
| --- | --- | --- | --- |
| Stock boxes, boundary near 255 | 1 and 2 | 1 and 2 | 1 |
| Boundary at 220, same volume identities (offline only) | 2 | 1 and 2 | 2 |
| Boundary at 220, fresh lower box | 2 | 2 | 2 |

The first floor explicitly includes the three original roof panels, six
cover pieces and three light bars. The original panels also belong to
visibility group 6 with that same equipment. The two side groups, 0 and 2,
both name 6 as a child. The copied roof belongs to no such group in either
package. These runs do not isolate the effect of the group links.

For the last row keep the map building, replace the first box with one
of the same footprint and bottom, and set its top and the second box's
bottom to 220. The new first box has a null volume reference. A fresh
box removes the correspondence with the old first floor that would
otherwise preserve its saved inclusions. The engine roof starts less
than 20 units below the new boundary. The four large roof panels flagged
by `two-floors` drop to zero. The interior and roof tile heights at the
sampled engine centres stay at 1.18 and 267.82. The edit affects a whole
station. It also changes listings for walls and vegetation.

## Tactical comparison

Use the isolated tactical test slot without aliens. Position a soldier
inside each engine, reselect and aim down the aisle. Check the requested
cursor floor and the HUD hit as well as the snapped cursor. Selection could
return the requested floor to 1, with the ray on the light bar at Z 241
and the cursor at rooftop height. For the lower comparison request floor 0
after aiming. Check the roof again from above.

In the stock-box run the lower hits were at Z 2.16 in both engines
(cursor Z 65.18). The source roof and its equipment disappeared and the
soldier was visible. The copy retained its roof and equipment over the
soldier. Both roofs were visible in the upper shots with hits near Z 269.
The editor's floor picker alone predicted both would stay covered below.

In the fresh-box run, the same overhead view of the copy at tile (50, 21)
gave the same lower hit and cursor height. The roof, light bar and cover
disappeared. The soldier and the aisle were visible. Raising the cursor
restored the roof and cover. Immediately after reselecting the soldier the
cursor still picked the light bar from that angle. One scroll down gave
the interior view. The original engine at tile (38, 11) still opened
at the same lower hit and closed again above. This checks both engines.
The carriage panels were checked in the package only. Neither run
exercised the scripted mission or the rest of the station.
