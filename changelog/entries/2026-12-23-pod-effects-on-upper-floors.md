### Check shared pod effects above a cutaway

The installed [mission guide](../../tools/mapmaking/skill/references/missions.md)
now tells map makers how to check both sides of an upper deck in Abduction
and Data Recovery. [EXP-242](../../research/experiments/EXP-242-pod-effects-on-upper-floors.md)
compared two listed groups with two unlisted groups in each mission. The results
and a map-level workaround are in [F-1055](../../research/findings-register.md#rendering)
and [KB-225](../../KNOWN-BUGS.md).

The lab checks compared visible remnants and actor flags after a floor change.
The ordinary floor listing remains unchanged because omitting it left effects
in the air in Abduction. The underlying visibility conflict is open.
This is guidance for the existing mission workflow. No command, editor view
or package behaviour changed. The skill text and repository checks passed.
