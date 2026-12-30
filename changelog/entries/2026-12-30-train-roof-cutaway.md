### Check both the original and copied roof in battle

[EXP-266](../../research/experiments/EXP-266-train-roof-cutaway.md) and
[F-1080](../../research/findings-register.md) record an exception to the
floor-list prediction. The two trains matched in the editor while only
the original opened in the lower view in battle. [KB-48](../../KNOWN-BUGS.md)
remains open. A replacement lower box and a shared boundary below the old
one cleared the copied roof without moving either train.

The [installed building guide](../../tools/mapmaking/skill/references/buildings.md)
describes the workaround and the risks to other pieces on that floor.
Agents can use the existing `mapmaker check build <key> --only floors`
and compare the views in battle. The floor check found four panels on
two floors before the edit and none afterwards. Checked both packages in
LWR 3, the floor-list and skill-text tests, and the repo suite. No change
to editor controls or build logic. Visibility group links remain untested
in isolation.
