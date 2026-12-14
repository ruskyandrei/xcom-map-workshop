### `mapmaker check play` names each climb, drop, ladder and door on a route by its tiles

A route's note said "by ClimbOnto x1, DropDown x1": how many of each link the way took, but not where, so a trial agent
could not find the climb it did not expect.

- [play_checks_map.py](../../tools/mapmaking/play_checks_map.py): `way_links` gives a way's links other than plain
  steps in order, each with the two tiles it joins; a route's note names them ("in 2 moves, by ClimbOnto [13, 2, 0]
  to [13, 3, 1]"), up to eight and then how many more, and the answer's data gives every one
  (`coverage.routes.ways[].links`: kind, at, to). A room's note names the nearest destination it measured and the
  links on the way to it the same way. The intent's notes in the module say so.
- The skill's checklist ([checklist.md](../../tools/mapmaking/skill/references/checklist.md)) says what a route's
  note names.

Checked: [test_play_checks_map.py](../../tools/mapmaking/tests/test_play_checks_map.py)
`Routes.test_each_climb_drop_and_door_is_named_by_its_tiles`, through `check_play` on the made-up yard with a
platform a level high: the route onto it names its ClimbOnto by the two tiles, the data holds it, and a long way's
list is bounded with the count of the rest. Before, the note said "by ClimbOnto x1". The other route, room and door
tests are unchanged.

Agent use: the answer of `mapmaker check play <key> --intent <file>` says it; `data.coverage.routes.ways[].links`
gives them to a script.

Known gaps: none known.
