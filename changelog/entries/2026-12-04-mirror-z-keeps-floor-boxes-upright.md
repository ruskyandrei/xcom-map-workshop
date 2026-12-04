### Mirror Z leaves a building's floor boxes upright

Review finding 9 of the size tool review: the boxes' panel offers Mirror X and Y only, but Alt+Z and Shift+Alt+Z still
reached the command. They turned a building's floor boxes upside down: a box from 16 to 192 went to 0 to 176 about a
plane at 96, and a storey could land under the one it stood on while keeping its floor number.

- [mirror.js](../../tools/viewer/web/mirror.js): the command checks the axis when it starts, in place and for a copy.
  A selection with a floor box is left as it is by Mirror Z, and the hint says the boxes go across X or Y only so each
  storey stays above the one under it. For a copy the check also counts the map's own buildings that the copy takes
  along, and their boxes then take the tile plane, as the project's do. The plane's dead Z branch for boxes went, so
  [app.js](../../tools/viewer/web/app.js) gives the command the tile grid's corner as it is.
- The guide's Mirror table ([guide.html](../../tools/release/guide/guide.html)) and the controls table in
  [UI-GUIDELINES.md](../../UI-GUIDELINES.md) say so.
- Checked with the `mirror-building` browser check ([browser_size.py](../../tools/viewer/tests/browser_size.py)
  `check_mirror_building`). With a building picked whole, it presses Alt+Z and Shift+Alt+Z and checks that the boxes
  and the piece are unchanged, that no undo step or copy was made, and that the hint names X or Y. The check failed on
  the code before the fix, with every box reflected in height, and it passes after.
