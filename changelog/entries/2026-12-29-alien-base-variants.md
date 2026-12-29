### Checked Alien Base Assault variants and command positions

[EXP-260](../../research/experiments/EXP-260-alien-base-variants.md) compares
both stock bases, checks the Additional record offline and records
type 8 battles in LWR 3.00.02. The renamed entrance, two supplied command
groups, a tactical reload and the victory conversation worked across the
runs. The tests used debug enemies and quick builds. Campaign selection
and rewards are untested.

The installed map-making references now distinguish [keeping a story
mission](../../tools/mapmaking/skill/references/base-map.md) from clearing
it and give [assault checks](../../tools/mapmaking/skill/references/missions.md#alien-base-assault).
Agents can inspect the original record with `mapmaker settings show` and
compare `mapmaker compile` with and without a large backdrop.
[KB-232](../../KNOWN-BUGS.md#open) tracks a false warning about enclosed
spawn points. [F-1073](../../research/findings-register.md#map-making)
and [F-1074](../../research/findings-register.md#tiles-cover-and-placement)
record the limits. Verified the skill examples, identity and entrance tests
and the repository checks. The editor and command behaviour are unchanged.
