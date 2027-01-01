### Check the floor under a broken Scout door

Recorded the missing crossing beside the power source on Forest Railway
Crash in [EXP-272](../../research/experiments/EXP-272-scout-threshold.md),
[F-1087](../../research/findings-register.md#tiles-cover-and-placement)
and [KB-236](../../KNOWN-BUGS.md#open). The installed map-making skill's
[crash guidance](../../tools/mapmaking/skill/references/missions.md#crashed-ufos)
now shows how to check each sill with `mapmaker tactical tile` and
require a stop there with `mapmaker tactical route --via` in both directions.

Compared the reported save, the original build and a Quick Build with
Floor enabled on the wreck. Checked the single override with
`mapmaker patch apply` in a separate workspace. The lab quicksave gained
all 12 directed ground links across the three lanes. A soldier walked
through the centre in both directions. The active project,
distributed map pack and existing saves have not been updated.

Also recorded the older baseline blocking comparison pictures as
[KB-237](../../KNOWN-BUGS.md#open) and
[F-1088](../../research/findings-register.md#map-making).
The compile comparison with `--no-pictures` found no new warnings or errors.
Visual review against the upgraded snapshot marked only the door.
The skill text tests and repository checks passed.
