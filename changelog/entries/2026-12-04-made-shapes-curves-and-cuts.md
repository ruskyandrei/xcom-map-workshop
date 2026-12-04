### Made shapes: rounded corners, turns, turned ends, and a shape too large for one mesh made as several

The made shells plan's stage S3, in version 1 of the shape's record.

- **Rounded corners** ([made_shell_sweep.py](../../tools/bake/made_shell_sweep.py)): a path point's `corner: 'round'`
  with its `radius` is an arc tangent to both runs, cut into chords by the shape's tolerance; along it the profile's
  normals are the mean of the runs' frames and the texture runs on along the path's middle line, so it shades and
  textures as one curve. A radius too large for the runs beside it is refused by name (`corner`).
- **Turns** ([made_shell_turn.py](../../tools/bake/made_shell_turn.py), new): a profile in (r, z) turned about the
  part's z axis from `from` to `to` degrees, in steps cut by the tolerance at its farthest point; a point on the axis
  stays one point (a dome's crown, its faces there triangles); a turn short of all the way round has `open` or `flat`
  ends. Its texture runs round it at its rim's radius, its lightmap a chart for each smooth run of its profile. Its
  collision is thin pieces or filled, turned a step at a time.
- **Turned ends**: a sweep's end `{turn: degrees}` is the profile's half on the right of u = 0 turned outward about
  that line (180 degrees: a vault's rounded end, a pipe's round end), meeting the sweep's own last points; a profile
  that is not its own mirror about u = 0 is refused (`end`). Its collision is turned with it.
- **Charts on curved runs**: a sweep's chart is a smooth stretch of its path (runs joined by smooth points) by a smooth
  run of its profile, broken at a mitre and where it would grow longer than one chart holds; a run longer than that
  is cut into equal runs.
- **Too large for one mesh** ([made_shell.py](../../tools/bake/made_shell.py) `groups`, `cut_count`, `build_all`):
  each face carries its cut (a sweep's run, a turn's step, a plate); a shape over 65,535 vertices or whose charts a
  1,024-texel lightmap can't hold is shared out between meshes by whole cuts in order, each mesh with its own share of
  each chart, so the meshes hold the same points with the same normals and texture where they meet; its collision is
  made whole and each element goes to the mesh it stands in. The compiler makes a copy `<actor>_part<k>` for each
  mesh, with `shell.cut: [k, n]` ([made_edits.py](../../tools/editor/made_edits.py) `split_shell`,
  [compiler.py](../../tools/editor/compiler.py), note `made-shell-cut`), each standing in its own mesh's box; a `cut`
  written in a record is refused. The editor's preview draws every mesh
  ([generated.py](../../tools/viewer/generated.py)).
- **Decks:** a structure shape whose record turns its floor on (a deck, a roof walk: a structure is no floor by
  default) brings cursor floors of its own over its box as a made floor does
  ([made_cursors.py](../../tools/bake/made_cursors.py) `is_deck`, `build_slabs`; the compiler's
  `made_edits.made_slab_boxes`).
- **Docs:** [ARCHITECTURE.md](../../ARCHITECTURE.md), [editor-contracts.md](../../research/editor-contracts.md).

Checked: bake tests (`test_made_shell.py` `Curves` and `Cuts`: a rounded corner's arc, its shading and texture going
on round it, watertight and closed by its ends, a radius too large refused; a dome facing out, closed at its crown, on
its sphere within the tolerance; a half turn with flat ends and its texture's length; a profile across the axis
refused; a vault with turned ends closed and facing out; an unmirrored profile refused; no part's texture mirrored; a
kerb of about 107,000 vertices made as three meshes under both limits, their triangles the whole's, the same points,
normals and texture where they meet, the collision shared out whole, refused whole, a mesh name and box each; a long
run cut into runs one chart holds; `Decks`: a deck's cursor floors, none for a structure or a ground shape), compiler
tests (copies with their cuts, a hand-written cut refused), the preview's test (a cut shape drawn whole), the editor,
viewer and repo suites.

Known gaps: the page's floors control does not show a deck's own cursor floors yet (the Build makes them); a plate is
one cut, so a plate too large for one mesh is refused by the compiler (its top cut by lines comes later); nothing of
this stage was played yet (experiments E3, E4 and E7).
