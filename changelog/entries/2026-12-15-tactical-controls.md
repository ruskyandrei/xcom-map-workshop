### Simplify Tactical Preview and adjust either marker's height

The [Views menu and inspector](../../tools/viewer/web/index.html) keep Inspect and Movement.
[Inspect](../../tools/viewer/web/tactical_wiring.js) shows line of sight and shot type.
Use the height buttons or Alt+wheel over a [marker](../../tools/viewer/web/tactical_overlay.js).
[Pair queries](../../tools/bake/tile_pair.py) recalculate sight, distance and cover at those levels.
Zero restores the floor. An offset marker has no ground cover or lean.

[Movement](../../tools/viewer/web/tactical_movement.js) shows [blue move and yellow dash reach](../../tools/viewer/web/tactical_area.js) as
soon as there is a start. The only setting is effective soldier mobility, initially 12.
[Movement limits](../../tools/shapes/tactical_routes.py) follow LWR's SetDashing calculation.
Multiply mobility by 2.4 and truncate before converting metres to link costs at 64/96.
The stored links are estimates. Airborne positions and dash reach still need in-game confirmation.

The [guide](../../tools/release/guide/guide.html#tactical) and [installed skill](../../tools/mapmaking/skill/SKILL.md)
cover the controls. See [mapmaker](../../tools/mapmaking/tactical_commands.py) tactical pair --help for
--from-lift and --to-lift and tactical range --help for --mobility. Check the returned endpoint heights,
sight and reach bands. Explicit budgets and area scans remain available from the command line.

[Grid tests](../../tools/bake/tests/test_tactical_tiles.py) cover changing sight, solid cells, reversal
and dash rounding. [Command tests](../../tools/mapmaking/tests/test_build_checks.py) check both options.
[Browser checks](../../tools/viewer/tests/browser_tactical.py) covered both markers, swaps, automatic
reach and editing mobility. Also checked Alt+wheel in the view, inspector widths from 800 to 1280,
a nine-second pan with both markers, page names, targeted tactical and skill tests and repository checks.
No game was launched.
