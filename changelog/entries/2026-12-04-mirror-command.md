### The Mirror command: what is picked mirrored across the gizmo's axis, one undo step

Stage M of the size tool plan: the Place fold's new Mirror row (X, Y, Z) and Alt+X, Alt+Y, Alt+Z mirror what is picked
across the plane through the gizmo's pivot (the active piece's own, or the selection's middle: the C key's setting)
square to that axis of the gizmo as it shows them (the world's, or with the X key the active piece's own). One undo
step, labelled Mirror; Shift (with a click or the key) makes a mirrored copy, the original staying and the copy picked,
one undo step through the clipboard's records. Mirrored twice, a thing stands as it stood.

- Each kind in its own way ([mirror.js](../../tools/viewer/web/mirror.js) `createMirror`, `mirrorPlace`):
  - a piece with a left and a right (a level piece, a prop, a destructible, a fracturing wall, a car's parts): its pose
    and one axis of its size (`sizeBy`), the axis its own nearest the plane's normal, so it stays a rotation and is drawn
    and built mirrored as the game's own mirrored pieces are;
  - a door, a ladder or a physics asset: its place and facing only, its hinge side kept (the game never mirrors them;
    the hint says so);
  - a light, an effect or a sound: its place, and its forward axis the mirrored direction;
  - a cover block: the box at the mirrored place;
  - a building's floor box: the box at the mirrored place, the plane then the world's through the tile line or tile
    middle nearest the pivot, so it stays a box on the grid;
  - a piece made from numbers: not yet (it waits for its numbers' mirror, the next step), and the hint says it was
    left;
  - picked in their own views, a drop-in point and a landing zone stay on their tile and face the mirrored way
    ([spawns_wiring.js](../../tools/viewer/web/spawns_wiring.js) `mirrorSpawn`,
    [zones_wiring.js](../../tools/viewer/web/zones_wiring.js) `mirrorZone`), and diagonal cover marks go to their
    mirrored tiles across the tile line or middle halfway across them, each with its corners mirrored
    ([diagonal_wiring.js](../../tools/viewer/web/diagonal_wiring.js) `mirrorPicked`).
- Its rules, pure and tested ([mirror_rules.js](../../tools/viewer/web/mirror_rules.js), `mirror_rules_test.mjs`):
  the axis flipped, a size mirrored, the tile plane, a point, a facing, a box, a mark's diagonals and the reflection.
- The gizmo gives where its handles stand (`pivotFrame`). The row and its icon in
  [index.html](../../tools/viewer/web/index.html), its look in [style.css](../../tools/viewer/web/style.css), the
  keys in [navigation.js](../../tools/viewer/web/navigation.js). ARCHITECTURE.md has its row, UI-GUIDELINES.md's
  table of the controls every thing takes a row for it.

Checked: the browser check `mirror` ([browser_size.py](../../tools/viewer/tests/browser_size.py)) on the Bar on a test
server (a turned prop already sized mirrored by Mirror X with the world's axes, its box reflected across its pivot's
plane, twice back to where it stood; Mirror Y on its own axes, its own Y flipped and its rotation kept, twice back;
undo and redo; a Shift+click mirrored copy, the original staying, one undo step; the state read back writes the same;
a spot light picked with the prop mirrored by Alt+X, its place and forward axis reflected, its matrix a rotation, and
undone; a door mirrored by place only), with sized-pieces and spawns; the node and repo suites. Not yet: made pieces,
the Build of a mirrored piece (built in its own step), a game run. The Bar has no drop-in point of its own, so the
check's drop-in part did not run there.
