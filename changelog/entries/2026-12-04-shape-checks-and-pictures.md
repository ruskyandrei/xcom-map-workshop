### Shape checks, second part: the G and P checks with their report, pictures drawn by rays, the battle camera's numbers

The made-shells plan's stage S2 goes on: an agent's checks on a built map or a prefab test, their report, and the
pictures they and an agent look at. Nothing here is shipped, and nothing stops a Build or a save.

- **The checks** ([check.py](../../tools/shapes/check.py), a command and functions): G1 leaks (rays in about two
  thousand directions from every room tile at head height, and from every floor tile toward the battle camera at its
  eight turns, leaving the building's boxes with nothing met; gathered into holes, each with its place, size and the
  pieces round it, and the smallest hole the sampling could not have missed), G2 seen backs (turntable, battle camera
  with the floors cut away, and the rays from inside; a see-through face's back to judge), G3 open edges (closed by
  nothing within two units and seen; a made piece's long runs must be none, a game mesh's one to-judge finding a
  piece), G5 pieces through walls (rooms as tiles parted by what is drawn between them, a piece of another room or
  none met deep inside one; from outside, a room's own piece seen), G6 faces of two pieces in one plane over one
  another, G8 zero areas, slivers and a made piece's faces crossing, and to judge G4 seams (a crack along the edges,
  one piece entering another, a step) and G7 facets, arcs and kinks. Each finding has a code, a place (a prefab
  test's also in prefab space), the pieces it lies between, a size and a picture aimed at it; the report is
  report.json and report.md, a table and two lists, "must be none" and "to judge", with a sheet of pictures for each.
- **The play checks** ([play_checks.py](../../tools/shapes/play_checks.py), run with them): P1 floors (a roof top
  that is a floor, named with the first typed link that reaches it; floor tiles no soldier reaches from the ground,
  links typed as the game has them: climbs, ladders, drops, doors, an alien's jumps), P2 cover beside drawn pieces,
  P3 and P4 sight, walking and collision across the hull, P5 floor lists (a roof on two floors' lists, F-276), P6
  weight, and P7: the prefab built at four quarter turns on a test server and the reports set side by side
  (`check.py turns`).
- **Pictures by rays** ([sheets.py](../../tools/shapes/sheets.py)): cameras, the shade, pieces, checker, density and
  collision looks (a one-sided face's back magenta in all), the turntable, the battle camera's eight turns with the
  cutaway, eye height, side by side, inspect, a plan of floors and cover, and sheets of captioned pictures.
- **The battle camera's numbers** (audit A5, [made-shells-camera.md](../../research/made-shells-camera.md)): read
  from the game's script defaults without running it: direction (-0.59, 0.52, -0.62), 38.25 degrees down, a field of
  view of 70 degrees, 1256 units at zoom 1, zoom 0.25 to 4, turns of 45 degrees.
- [ARCHITECTURE.md](../../ARCHITECTURE.md) has rows for check.py and sheets.py.

Checked by [test_checks.py](../../tools/shapes/tests/test_checks.py), [test_play_checks.py](../../tools/shapes/tests/test_play_checks.py)
and [test_sheets.py](../../tools/shapes/tests/test_sheets.py) on made-up scenes: a known hole found with its place
and pieces, a tree beyond it not hiding it, a panel that casts no shadow closing it and a hidden piece casting a
hidden shadow not, a declared opening and a hidden ground closing, the battle camera seeing into a room with no roof,
a wall turned inside out, an open lid and one closed within two units, a beam through a wall, faces in one plane,
bad triangles, a crack and touching plates, facets, a roof reached up a face only when typed links count, a ramp and
an alien's jump, a roof on two floors' lists, a prefab turned four times, and the battle camera's numbers and turns.
Run on a quick test build of the Small UFO Claw Bow in about twenty seconds. The shapes and repo suites pass.
