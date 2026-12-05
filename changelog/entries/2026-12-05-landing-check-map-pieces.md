### The landing check counts the map's own pieces

A landing zone whose soldier point falls on a piece of the map that the project leaves standing (a parked car, a
skip, a crate) is warned of as one the project puts there is (`landing-blocked`, F-291), in the compile report and in
the Landing zones view's notes. The pieces counted are those the game counts for walking (their piece flags, a
project's Walking setting for the piece taken first), not hidden, not the landing's own frame and Skyranger, not
deleted or moved by the project (a moved one is checked as a copy), and standing on the ground: a box that starts
more than a quarter level under the zone's ground is the ground's (a terrain mesh's box reaches far under it), which
the floor check reads by its tiles. Compiler: [mission_edits.py](../../tools/editor/mission_edits.py) `map_blockers`
and `check_zones`; page: [zones_wiring.js](../../tools/viewer/web/zones_wiring.js) `zoneNotes`. Known bug KB-53 is
out of [KNOWN-BUGS.md](../../KNOWN-BUGS.md).

Checked: [test_compiler.py](../../tools/editor/tests/test_compiler.py) `test_a_zone_on_one_of_the_maps_own_pieces`
(a car on soldier point 4 warned of; deleted, moved away, walked through, a stream's piece, sunk ground and a
Skyranger not); the editor suite; every own landing of the 50 cached exports scanned with the same rule: none of
their unmoved soldier points reads as blocked (the first rule, without the ground and landing tests, gave 34 false
warnings on terrain meshes and two Skyrangers). The page's notes were checked by syntax only here.
