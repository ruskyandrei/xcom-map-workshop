### Restore floor checks on made canopies and show where a soldier takes cover

The [build](../../tools/bake/native_copy.py) enables the engine's vertical floor
trace for colliding made structures with Floor on, even when a scenery source
excluded it. Existing maps benefit on rebuild. The original piece and copies
with Floor off retain their settings.

[Mapmaker](../../tools/mapmaking/cover_checks.py) now shows the stored floor and
cover points together in `mapmaker cover why` and its JSON output. See the
[slope checks](../../tools/mapmaking/skill/references/cover-audit.md) and
[roof checks](../../tools/mapmaking/skill/references/buildings.md). A second
reviewer checked the command, help and missing-floor behaviour. No page or
controls changed.

Checked the [shell writer](../../tools/bake/tests/test_shell_build.py), the
[command](../../tools/mapmaking/tests/test_corner_leans.py), cover checks and
skill examples. A Quick build through `mapmaker build` restored 45 roof stops.
The build, cover and tactical tile checks and [three lab battles](../../research/experiments/EXP-241-slope-cover-and-canopy.md)
compare a detached pump roof and a rock on sloped ground. Moving the rock toward
its footing restored 50 cover after walking. Grappling worked after the floor fix.
Raising the top plate six units also allowed flight to land on the roof. The long flight
order stopped short and a short approach succeeded. Recorded a separate starter
restoration issue in [KB-224](../../KNOWN-BUGS.md).
