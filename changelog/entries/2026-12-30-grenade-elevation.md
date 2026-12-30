### Check grenade reach from high ground

[EXP-267](../../research/experiments/EXP-267-grenade-elevation.md) and
[F-1081](../../research/findings-register.md#map-making) trace the two
range checks and the path over a ledge. Two isolated LWR 3.00.02 battles
compared the cursor with the preview, tested normal confirmation and
verified a diagnostic ten-tile throw by detonation position and HP loss.
The file checks matched after both runs. A hand-only release adjustment
and the proposed downhill rule still need a gameplay prototype.

Agents find the close and distant throw checks under
[Roofs](../../tools/mapmaking/skill/references/buildings.md#roofs).
The skill-text and repository suites check the guidance and links.
The editor and its commands are unchanged. Only a battle can test the
game's throw path and confirmation.
