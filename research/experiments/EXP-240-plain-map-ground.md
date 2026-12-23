# EXP-240 · One walkable patch in place of the starter floor

22–23 December 2026. Use an isolated LWR 3.00.01 Abduction to check whether
the original flat planes have to stay in the level for deployment and movement.
The prior [pack check](EXP-239-installed-map-pack.md) used the original planes.

## Replacement trial

In a scratch workspace, start a 26 × 34 × 8 map. Keep the landing at
(−816, −720, 64), the sky, the starts and mission. Remove the 12 original
floor actors and lay a single ordinary asphalt patch with Floor on. Use Z −6
to 0 and one tile of overhang at every edge for this trial. Brush a two-tile
wood band from X −1728 to −192, centred at Y −432, with the picture brush.
There is no starter material assignment.

Both Quick and baked builds gave 6,716 stored movement links and 884 of 884
reachable destinations. The rebuilt routes matched. The play check also reached
every destination from the landing and back. No rooms or scripted routes were
specified.

Export the baked map as an additional drop-in pack and use the
[lab test procedure](../../tools/skills/game-test/SKILL.md). LWR read one map
and one landing record, loaded the Abduction and streamed its own landing intro.
Six soldiers deployed. The wood band was visible on the asphalt. The selected
soldier walked three tiles from (−624, −528) onto the band at (−913, −433),
crossing the old boundary between rows 8 and 9. The recorded height stayed
67.170. The check ended on the first turn. The game quit normally and the
original lab files matched after removing the pack.

## New project from the rebuilt 1.0.0 ZIP

Use the bundled launcher in a separate workspace with no development Python.
Create another 26 × 34 × 8 map. The saved project has one untextured patch at
Z −6 to 0 over the exact grid and no assigned material. All twelve original plates
are removed from play. Grow the grid to 29 × 37 × 8. The map maker still reports
2,496 × 3,264 units on the patch. Request the larger dimensions explicitly and
choose Ground Farm Outskirts Dirt, then paint the wood strip in the patch's local
coordinates. The patch is now 2,784 × 3,552 units. Add two emissive test boxes and
continuous rain.

Quick and fully lit builds each reported six starts, 8,171 movement links and
1,073 of 1,073 reachable destinations. The stored and rebuilt routes agreed.
The test specified no rooms or separate route targets. Package the lit map using
the installed Project Manager. The game loaded its Abduction and dropship intro
from the exported pack.
Six soldiers appeared on the selected dirt material. The wood strip, both
imported boxes and rain were visible together. A soldier walked three tiles
from (−624, −528) onto the strip at (−913, −433), remaining at Z 67.

The first corner view was under fog. Temporarily revealing the ground at
(480, 2016), beyond both original edges, showed uninterrupted dirt to the
outer corner. Restore the fog and save. Reloading brought back the moved
soldier at the same position, the painted path, both boxes and rain. The
battle check used a direct launch. The game quit normally and all original
lab files matched after restoration.
