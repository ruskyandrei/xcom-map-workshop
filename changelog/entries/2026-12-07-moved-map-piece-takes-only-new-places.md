### A moved piece of the map takes only the pod and Meld places newly in its box

- The compile's count of usable pod places and Meld points, and its warnings for a mission's objects
  ([mission_edits.py](../../tools/editor/mission_edits.py): `spawn-pod-places`, `spawn-meld-group`, `mission-object`,
  `mission-donor-place`), call a place lost when it lies in the box of a solid piece of the project. A piece of the
  map that the project moves or sizes is such a piece, and an unmoved one is never asked. So a piece whose box
  already held a place where the map has it (a large scout's earth collar: a ring whose box holds the whole ship,
  with the ship's pods and Meld points in it) raised the warnings as soon as it was moved at all: lowered by 2.7
  units, it cost a map two of five pod places, the command pod's among them, and every hard point of two Meld
  groups, in three warnings, while nothing had changed for any of them.
- A moved or sized piece of the map now takes a place only when the place was not in its box where the map has the
  piece (`stands_in`, with the box the piece had: `moved_from` in [compiler.py](../../tools/editor/compiler.py)).
  Moved onto a place it did not hold, it takes it as a copy does.
- Checked: a test of both cases in
  [test_compiler.py](../../tools/editor/tests/test_compiler.py) (`test_pod_places_and_meld_groups_are_counted_against_the_edit`:
  it fails without the change), the `editor` suite, and the two maps that showed it compiled again: the three
  warnings are gone and nothing else changed in their lists.
- Known gap: the test is still by boxes. A hollow piece moved far enough that its solid part comes to stand on a
  place its box already held is not warned of.
