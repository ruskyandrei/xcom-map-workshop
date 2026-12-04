### Mirror takes made pieces: walls, floors, roofs, ground shapes and rocks mirrored in their numbers

The Mirror command (Alt+X, Alt+Y, Alt+Z, the Place fold's Mirror buttons) now mirrors a piece made from numbers, which
it had left as it was. Its numbers are mirrored on the own axis nearest the gizmo's (made_mirror.js `mirroredMade`): a
wall's gaps and blasts, a floor's or roof's holes, the faces' sides and looks, a ground shape's corners, a rock's points
(a rock not moved by its corners takes its seed's points first) and the texture mapping. The new numbers are placed by
a shift and, where only that holds the mirror image exactly, a half turn about the piece's own Z. The piece stays at
scale 1, a pose that is a rotation. Where the numbers can't hold the mirror (a wall upside down), the piece is left as
it is and the hint says why. With Shift the mirrored copy is made the same way.

Where: [mirror.js](../../tools/viewer/web/mirror.js) (the made piece's part of `createMirror`), the seed's points from
[made_handles.js](../../tools/viewer/web/made_handles.js) (`seedPointsOf`), wired in
[app.js](../../tools/viewer/web/app.js).

Checked: the browser check `mirror-made` ([browser_size.py](../../tools/viewer/tests/browser_size.py)) on a test
server: a made wall with a gap off its middle and a floor with a hole off its middle, mirrored across X and Y, the gap
and the hole land at their mirror images in the world, and a mirror across Z leaves the wall as it was with the hint;
the made_mirror node test and test_made_mirror.py came with the pure part.

Gaps: how a mirrored made piece plays is checked in the game by the plan's runs.
