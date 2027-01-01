# EXP-277 · Height fog at zero, positive and disabled falloff

1 January 2027 · LWR 3 · KB-231 · [F-1072](../findings-register.md#rendering)

Load three copies of the Harbor scenery trial from
[EXP-259](EXP-259-harbor-height-fog.md) in fresh hidden battles. Keep
density 0.325 and height 1100. The disabled control differs from the
0.5 copy by the enabled flag alone. Read the persistent world's height
fog in each run. Lift tactical fog of war and use the same deck camera
at (817, 1634, 210), distance 1256, pitch −45 and yaw 295.

| Enabled | Falloff | Deck appearance | Mean RGB in the wall shadow |
| --- | ---: | --- | --- |
| Yes | 0 | Clear | 22.7, 24.5, 44.0 |
| Yes | 0.5 | Translucent violet haze | 46.0, 40.9, 63.1 |
| No | 0.5 | Clear | 22.7, 24.5, 44.0 |

At 1280 × 720 the sample used X 795–864, Y 220–253, away from the
squad. The landing differed between runs. Compare stationary terrain
only. The game log confirmed the three settings. Every session ended
normally and the pre-run files, saves, pack list and temporary libraries
were checked after each exit.

The [preview](../../tools/viewer/web/atmosphere_shader.js) now uses the
clear result at enabled zero. The editor explains why and the native
edit retains the authored value. Use positive falloff for reliable haze.
These observations cover the lab's DXVK renderer. The reported opaque
field on other setups remains unconfirmed.
