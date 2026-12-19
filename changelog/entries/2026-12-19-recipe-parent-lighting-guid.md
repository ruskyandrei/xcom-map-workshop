### A master's lighting GUID is each map's own: the recipe writes the destination's, the copy carries URB_Bar's

Reading back the private trial package for the game run EXP-196 (a model built by the control's copy and by the recipe
side by side on URB_CommercialStreet) showed the two instances 33 bytes apart: their net index, their own LightingGuid
(by name, as before) and their ParentLightingGuid. A master's LightingGuid differs from map to map, and every instance
of a map carries its own map's; the recipe writes the destination's, while the copy carries URB_Bar's into every map.
No code changes: the finding records it, and EXP-196 is the first run to draw the copy on a map other than URB_Bar.

- [Findings](../../research/findings-register.md) F-697: the second point.

How a user or an agent finds it: F-697 in the findings register; `mapmaker asset show` names each slot's route.

Checked: the trial package read back (both bastions' instances byte for byte, each map's master and its instances'
ParentLightingGuid read from the install's URB_Bar and URB_CommercialStreet); `run_tests.py repo`.
