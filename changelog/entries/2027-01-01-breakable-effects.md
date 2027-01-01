### Trace the effects left behind when a copied prop breaks

[EXP-270](../../research/experiments/EXP-270-breakable-effects.md) compares
the editor's output with a private test map that reconnects two emitter
references. The original build left the hologram and green glow over the
wrecks. The reconnected pair lost both effects in the same battle.
Recorded [the copy problem](../../research/findings-register.md#damage-and-glass)
and [the point light classification](../../research/findings-register.md#rendering)
as [KB-234 and KB-235](../../KNOWN-BUGS.md#open).

The installed map-making skill's [lamp guidance](../../tools/mapmaking/skill/references/light-weather.md#lamps-and-room-lights)
now explains how to find nearby effects with `mapmaker scene near` and check
the copy and the original after a break. Checked stock packages, temporary
builds, the lab battle, and the relevant compiler, viewer, writer, mapmaking
and repository tests. No editor behaviour or commands changed. Same-map
copy targets were checked offline. Save reload and new switchable lights
remain untested.
