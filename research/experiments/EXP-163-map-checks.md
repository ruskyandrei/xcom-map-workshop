# EXP-163 · Cleared buildings and corner leans

15 December 2026. Offline checks in scratch. Original project files and builds were left in place.

## Cleared volumes (F-277)

Use a pieces clear on URB_FastFood with the original geometry restored and no building records.
Repeat with a one-floor project building. Read the active buildings from the quick packages with
[the survey](../../tools/bake/buildings.py). The original volume 1 has two floors and 3 has one.
Both survived in both packages. Volume 2 has no floors. The extra building was present in the second.
This isolates the same building record a paste adds. The trial's prefab and its paste were unavailable.

The compiler now tells the clear which volumes still have original members. A changed building still
follows its edit and an explicit deletion still wins. Check the cursor and roof in a battle separately.

## Corner lean (F-407)

Read the saved crash variant of LSmallScout_River and a fresh quick build of the same revision (17).
The older trial reported revision 16. The original project and package for that revision were unavailable.
The [audit](../../tools/mapmaking/corner_leans.py) found one disagreement in each revision 17 package.
At (31, 6, 1), south face, left toward (30, 6, 1), the stored word 0x6 has high cover and no lean.
The lateral and forward probes were clear. The supporting floor and the probe ground were both at 75.05.
The step would reveal six more tiles in the offline lane check. No change to the game's rule follows
from a disagreement alone. Compare the construction-time collision and floor inputs with readback next.
