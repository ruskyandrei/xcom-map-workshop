### Made shapes: a loft takes free sections, so what fit.bridge makes is built

`fit.bridge` lofts from one open edge to another, but `make.loft` wrote its sections as lists of points in the
part's frame. The Build's loft takes only sections in a plane ({at, turn, scale, points in that plane}), so the
compiler refused every bridge: "part 1's section 0 is {at, turn, scale, points, crease}". Its test looked at the
numbers and never built them. Open edges are seldom planar (a blister's rim band, a dome's edge), so a bridge needs
sections in no plane.

- A loft's section may be free ([made_shell_loft.py](../../tools/bake/made_shell_loft.py)): {free: true, points
  [[x, y, z, {options}] ...], crease}, its points in the part's frame, with no at, turn, scale or arcs.
  - It takes the plane square to the way the loft goes there (from the section before to the one after). Its line is
    laid on that plane from its first point toward its last, for its lengths, bands and facing.
  - Every point of the surface made there lands back on the section's own points: a point an opening adds lands on
    its stretch.
  - A free section faces its line's right seen looking back along the loft, as a planar one does.
  - Planar and free sections may be mixed.
- [make.loft](../../tools/shapes/make.py) writes free sections, its first section's options for every one, so
  [fit.bridge](../../tools/shapes/fit.py) gives numbers the compiler and the Build take.
- Checked:
  - `test_made_shell_parts.FreeSections`: a loft of three bent free sections passes through all their points, faces
    up, keeps its band, has shell collision under its surface and takes an opening; a planar section among free
    ones; free sections it can't take refused (at, an arc, a point twice, too few points, points of two numbers);
  - `test_fit.Bridge`: the bridge from a vault's end is taken by the compiler's rule, built through all its sections'
    points and faces out of the vault; the bridge between two rings is a tube open only at its two ends;
  - the bake, shapes and editor suites.
- Found making the made shells plan's stage S8 bow, whose cap and arm joins are bridges.
