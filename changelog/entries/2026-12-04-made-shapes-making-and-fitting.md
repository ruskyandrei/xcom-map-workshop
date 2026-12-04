### Made shapes made and fitted from numbers: the making library, the fitting tools, and a sweep's end on a plane

Two libraries for the agent that makes shells (the made shells plan, sections 7.1 and 7.3), not shipped, and one
option added to the shell kind.

- [make.py](../../tools/shapes/make.py) (7.1, its first half) writes a shell record's numbers so that no one writes
  them by hand:
  - profiles: `line` (a band shared out by length), `arc`, `join`, `fillet`, `offset`, `mirror`, `symmetric`, the
    ready `rect`, `circle`, `bullnose`, `cove` and `batter`, and `from_piece` (a kit piece's own section as a profile,
    each stretch its slot's skin and the piece's own texture coordinates as its band, drawn exactly as read:
    `exact_band` gives back the band's inset);
  - paths: `polyline`, `arc_path` (tangent runs with rounded corners, so the sweep draws the arc itself),
    `rounded_rect`, `loop_round(tiles)` (the outline of a set of tiles, offset and rounded, holes as paths of their
    own), `offset_path` and `from_piece_edge` (a piece's open edge, simplified to a tolerance);
  - parts: `sweep`, `turn`, `plate`, and as numbers only `loft` and `opening` (the shell kind does not know them yet:
    the compiler's check refuses them);
  - `cut_for_floors(shell, floors, ...)`: a shape cut in two at a height where a building's floor boxes overlap, by
    F-87's rule (plan 6.5), both halves read against the rule before they are given back;
  - records: `look`, `skin`, `Skins`, `catalogue_band` (a band of the band catalogue as a line's band, its world
    height and repeat), `shell`, `record(donor, skins, parts)`, and `check_record`: the compiler's own check
    (`MadeEdits.shell_valid`) and the Build's (`made_shell.build_all`), with the meshes, triangles, collision elements
    and box it makes.
- [fit.py](../../tools/shapes/fit.py) (7.3) makes parts that start from a piece's own shape:
  - `carry_on(piece, edge, path)`: a sweep whose profile is the piece's own section at its open edge, carried along a
    path (the edge itself by default), each stretch the piece's material, its texture's v the piece's own and its u
    running on from where the section was cut;
  - `bridge(a, b)`: a loft between two open edges, with sections between them that leave and reach each edge the way
    its surface goes on;
  - `close(edge)`: a plate in a closed edge's plane, or a turned cap over a round one;
  - `cover(seam)`: a strip along the line where two pieces meet (`seam_between`);
  - `meet(part, wall)`: a sweep's end cut on a wall's plane.
- [made_shell_sweep.py](../../tools/bake/made_shell_sweep.py): an open path's first or last point may carry `plane:
  [nx, ny, nz]`, the sweep's end cut on that plane through the point (its flat end lying in it, its collision cut
  with it); refused on a middle point or a closed path, with a zero normal, a turned end, or a plane within 3 degrees
  of the run. A rounded corner whose arc takes a whole run now ends on that run's point (before, a run of no length
  was left there and the sweep folded). Noted in [editor-contracts.md](../../research/editor-contracts.md).
- [ARCHITECTURE.md](../../ARCHITECTURE.md) section 2's rows for make.py and fit.py.

Checked: [test_make.py](../../tools/shapes/tests/test_make.py) (26 tests: profiles, paths, a vault's section as a
profile, records checked and refused by the compiler's rule, skins, the catalogue's band, cut_for_floors on the small
scout's overlapping boxes), [test_fit.py](../../tools/shapes/tests/test_fit.py) (13: a vault carried on past its end
meets it exactly with its texture running on, either way round; a sloped sheet carried along its own edge; a
bridge; a plate and a cap; a trim; a met end), [test_made_shell_end_plane.py](../../tools/bake/tests/test_made_shell_end_plane.py)
(5); the shapes, repo and bake (made shapes) suites, the editor's and viewer's made-piece tests. One real run on
LSmallScout_River (no game): the dome's rim on the side shell carried on along the rim builds as a made roof of 136
to 166 triangles; its top lies 8 to 9 units from the dome on the middle, up to 60 to 69 at the far ends, where the
dome curves away from a section carried straight.

Known gaps: the shell kind does not know `loft` or openings yet, so `bridge`'s parts and openings are refused by the
compiler until a later stage adds them; a carried-on sweep keeps u the same across a station, so a piece whose texture
is laid at a slant across its section (the scout's dome) does not run on exactly; a deep profile along a finely
followed rim folds (the rim was followed at a 20-unit tolerance); the cut by floors and the end plane are not seen
in the game yet.
