### Review visibility, flanks, bottlenecks and exposure

The [area controls](../../tools/viewer/web/tactical_area.js) and [mapmaker tactical scan](../../tools/mapmaking/tactical_commands.py)
use the same [area checks](../../tools/shapes/tactical_scan.py). Pick a direction and level for
sight or flanks. Movement reports directed losses and separates open tiles, cover facing away and
sight from the start. See the shipped [skill](../../tools/mapmaking/skill/SKILL.md) and scan --help.
Checked both pair directions, cancellation, open patches, the alternate-exit regression and the browser.
Cut candidates are not exhaustive on directed graphs. The result counts losses from one start.
