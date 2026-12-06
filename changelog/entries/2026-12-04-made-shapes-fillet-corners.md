### Made shapes: a sweep's corner may be a fillet, rounded as the game rounds its hips

A sweep's path turned its corners two ways: a mitre (a crease on the bisecting plane) or `round` (the path itself on
an arc, every line of the profile on an arc about one centre). The game's rounded corners are neither. The abductor's
roof corner piece (AbductorRoofAngleCorner) is a hip whose every contour line rounds the corner on an arc of 41,
whatever its height (kit.outline from 0.5 to 155: its side and its diagonal point always 12.0 apart), its ridge
keeping its corner. The first made Claw bow mitred its vaults' corners, and the second pair of eyes picked them out
against the game's rounded ones. A `round` corner can't stand in: it rounds the ridge too, which then leaves the
pieces beside it.

- [made_shell_sweep.py](../../tools/bake/made_shell_sweep.py): a path point's corner may be `fillet` with a radius
  (0.5 to 100,000, as `round`'s). Every profile point's own line turns the corner on an arc tangent to its two runs,
  of the radius or of the point's distance from the path across the turn where that is less, so the path's own line
  (a ridge) keeps its corner. All the arcs are cut at the same stations, FILLET_STEP (15) degrees apart at most and an
  even count, and shaded smooth (each station's normals turned with it). Each line's texture runs on along its own arc
  at its own length, from the run before up to the arc's middle and from the run after back to it, meeting itself in
  the middle as at a mitre; the game's corner piece does the same along its diagonal. The middle starts a new chart.
  A fillet whose arcs don't fit their runs is refused as a fold, naming the fillet; one whose arc takes a whole run is
  refused as a corner.
- [make.polyline](../../tools/shapes/make.py) takes `corner='fillet'` as it takes `round`.
- Checked: `test_made_shell.Curves`: a slope inside an L's fillet, each line on its arc of the radius or its distance
  (the ridge in one place), one normal at every point but the ridge's corner, the texture meeting itself only on the
  bisecting plane, at its own length round each arc; a filleted box is watertight; a run too short is refused.
  `test_make.Paths.test_a_polyline_with_fillets`. The bake, shapes, editor and repo suites.
- Found making the made shells plan's stage S8 bow a second time, whose inside corners are the abductor roof edge's
  section carried round a fillet of 41.
