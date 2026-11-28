### Align turns the others to the target's rotation (the Turn tick)

Align lined the others up with the target by moving them only (Discord S24). Grid (L) already rounds the turn to the
Snap setting's angular step; what was missing was turning the others to stand as the target does.

- **Changed:**
  - [index.html](../../tools/viewer/web/index.html): a fourth tick in the Align row after X, Y and Z, **Turn**
    (`#alignTurn`), in the row's own pattern; [style.css](../../tools/viewer/web/style.css) gives it the text colour
    (it is no axis) and lets the row wrap where the panel is too narrow for its ticks, the edge choice and the button
    on one line (looked at 1280, 1024 and 800 wide: the choice and the button go to a second line, readable).
  - [align.js](../../tools/viewer/web/align.js) `align()`: with Turn ticked each other unit is first given the target's
    rotation (all three angles, as the Place fields show it), about its lead's pivot or, with the rail's Pivot on
    Centre, its box's middle (the choice a typed turn makes); with axes ticked too its box is measured after the turn;
    one undo step. A unit's lead is its assembly's pivot piece, else the active piece, else its first, so a group, a
    locked group or an assembly turns as one. A piece with a pose rule (a ladder, door, car, van or fracturing piece)
    turned off its game pose is turned all the same, and the hint says how many and that Game pose puts one back.
    `#alignGo` is enabled by an axis or Turn; the choice is remembered with the others. An explicit command: it rounds
    nothing, whatever Snap says. [gizmo.js](../../tools/viewer/web/gizmo.js) `turnMove`, beside `recipeMove`;
    [app.js](../../tools/viewer/web/app.js) hands Align the assemblies and the pose rule.
  - The guide's Align item says what Turn does.
- **Checked:** the browser's `align` check ([browser_smoke.py](../../tools/viewer/tests/browser_smoke.py)
  `check_align_turn` and the group case): Turn alone (the target's rotation taken, the pivot not moved, one undo
  step), Turn with X by low edges (turned, then its low edge on the target's), the Centre pivot (the box's middle a
  fixed point of the move), a door turned off its game pose (said in the hint), a group turned by one move.
- **Known gaps:** lights, effects and floor boxes are not in Align, as before. The guide's Align picture shows the
  row without the tick until it is taken again.
