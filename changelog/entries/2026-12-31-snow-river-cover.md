### Check the soldier's cover after the last step

Recorded a missed high shield on both Snow Outpost maps in
[EXP-268](../../research/experiments/EXP-268-snow-river-cover.md),
[F-1082](../../research/findings-register.md#tiles-cover-and-placement)
and [KB-233](../../KNOWN-BUGS.md#open). The installed map-making skill's
[cover audit](../../tools/mapmaking/skill/references/cover-audit.md#a-soldier-loses-cover-on-arrival)
now explains how to compare the floor and stance with the existing
`mapmaker cover why` command and what to check in battle.

Checked the command's tile report, the full builds, fresh tactical saves
and actual moves in the isolated lab. The reported position gave zero
cover in both battles despite the high shield in both saves. The cause
still needs a controlled comparison. No maps or editor behaviour changed.
The skill text tests and repository checks passed.
