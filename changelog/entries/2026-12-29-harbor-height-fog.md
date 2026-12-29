### Checked height fog and VSync on The Harbor

[The battle checks](../../research/experiments/EXP-259-harbor-height-fog.md)
compare two Harbor releases, a change to falloff alone and forced VSync
settings. [F-1072](../../research/findings-register.md#rendering) and
[KB-231](../../KNOWN-BUGS.md#open) record the discrepancy between preview
and battle at zero falloff. The reported intermittent blackout and
flashing remain unconfirmed.

The [mapmaking guidance](../../tools/mapmaking/skill/references/light-weather.md#time-of-day-fog-and-colour)
now explains how to check falloff and turn off height fog. In a temporary
workspace, `mapmaker settings show` distinguished a saved zero from
0.5 and showed the separate enabled flag. The atmosphere, settings,
skill text and repository checks passed. No editor controls, build
output or command syntax changed.
