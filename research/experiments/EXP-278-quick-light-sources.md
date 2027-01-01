# EXP-278 · Quick lighting after removing the Farm UFO

1 January 2027 · LWR 3 · KB-41 · [F-267](../findings-register.md#rendering)

On LAbductor_FarmOutskirts, remove 400 pieces of the UFO layer. Add an
864 × 864 grass patch at (−2352, −1009, 196) using XComLevelActor_273.
Its centre is near the railing from the earlier report. The original
asphalt project is a different edit.

On the unchanged source package, [even_light](../../tools/bake/frac_walls.py)
over that box chose XComFracLevelActor_28. Excluding the actors
scheduled for removal chose XComLevelActor_1280. The Quick Build's
generated piece record confirmed static mesh component 414 of the latter
and the light stage reported one sample and zero inherited fallbacks.
The baked build gave the same patch its own 108 × 120 lightmap rectangle.

Load each completed build separately on the first landed mission record.
Check the loaded map and intro in the log. Lift tactical fog of war and
look down at (−1920, −577, 196) with field of view 75, distance 1256,
pitch −89 and yaw 295. The log showed the same height fog in both runs.
The UFO was absent. The same grass square filled the centre of both views.

| Build | Mean RGB in the central 256 × 256 pixels at 1280 × 720 |
| --- | --- |
| Quick | 61.4, 70.6, 38.5 |
| Baked | 83.2, 100.4, 54.2 |

Quick was darker and more evenly lit. The writer record identifies the
source. The images alone cannot do that or isolate the effect of sunlight.
When all candidates are excluded the sampler returns no result and the
donor's original lighting remains. Bake to judge final colour and shadows.

Both hidden sessions ended normally. The lab configuration, saves, logs,
screenshots, packs, staged packages and temporary libraries matched their
pre-run inventories after each exit.
