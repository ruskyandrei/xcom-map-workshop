### KB-37 recorded: over a grown grid's new area the battle's camera turns straight down

A report on Act1_IntroLevel grown from 19 to 35 tiles deep: the battle's camera often turned to look straight down,
as if inside a wall. Cause read offline (findings register F-252): the map's camera blocking volumes stand just
outside its own grid, the game's camera (`XGCameraView.PitchCameraToAvoidObstacles`) turns down step by step whenever
it stands inside one, and the Build's grid growth (`shell.py --grid`) leaves them where the new area now is. The
project's landing zone stands inside one of them. Recorded in [KNOWN-BUGS.md](../../KNOWN-BUGS.md) as KB-37 with a
workaround, and in [the findings register](../../research/findings-register.md) with a likely fix (take out, as the
grid grows, the volumes outside the map's own grid that reach into the added area). Not played; nothing in the tools
changed.
