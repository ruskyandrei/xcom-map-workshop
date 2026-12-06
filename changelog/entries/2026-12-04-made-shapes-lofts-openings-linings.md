### Made shapes: lofts, openings, and thickness with linings

The made shells plan's stage S5 (its geometry), in version 1 of the shape's record.

- **Lofts** ([made_shell_loft.py](../../tools/bake/made_shell_loft.py), new): a part `{kind: 'loft', sections: [...]}`,
  a surface through two to 128 sections of one point count. Each section is a profile placed in the part's frame
  (`at`, `turn` as a part's, `scale` one number or [across, up], 0 a tip at either end), its points u along its own y
  and v along its own z; the first section's options (skin, band, crease) are every section's, a later one giving only
  its own arcs, each stretch cut into as many chords in every section as its roundest needs
  ([made_shell_profile.py](../../tools/bake/made_shell_profile.py) `expand_sections`). Along, the surface passes
  through each section on a cubic (Catmull-Rom tangents by the sections' spacing), straight between two sections and
  broken at a section marked `crease`, cut into rows by the shape's tolerance. It faces the profile's right whichever
  way the sections follow one another; a corner's normal is the mean of the faces round it on its smooth run across and
  smooth stretch along; its texture runs along by the distance its points have come on average (never mirrored) and
  across by the first section's bands or the skin's repeat; a chart for each smooth run across on each smooth stretch
  along (a creased section or one chart's length starts a new one). Ends `open` or `flat`; `closed` sections make a
  tube; `sides`, `thickness`, `openings` as below. Each row's faces carry their row as their cut, so a loft too large
  for one mesh is cut at a section or at a row between two, either side holding the same points, normals and texture.
  Collision `shell` (a simplified line, a point kept in every section where any keeps it, along rows by the collision's
  tolerance) or `solid` (the first section's convex pieces carried to every section).
- **Thickness and linings** (`made_shell_profile.lined`): a sweep's, turn's or loft's profile may have a `thickness`
  (sides 1): the surface and its lining, the line moved that far behind it with mitred corners and facing away, in
  `liningSkin`, an open profile's two ends across the thickness and an opening's reveals in `edgeSkin`. A lined profile
  is built as the closed ring (or, for a closed profile, the two rings) it makes, so flat ends fill it, turned ends turn
  it and a turn's lining meets the axis where the turn does; its `shell` collision is that band, the profile's
  thickness in place of the record's. A thickness more than the profile's bends allow is refused (`thickness`), as are
  a thickness with two sides and a lining skin with no thickness.
- **Openings** ([made_shell_opening.py](../../tools/bake/made_shell_opening.py), new): a sweep's, turn's or loft's
  `openings: [{s0, s1, t0, t1}]`, a rectangle from s0 to s1 along the surface (the distance its texture runs by: a
  sweep's path as drawn, a turn's round its largest radius, a loft's average distance from its first section) and from
  t0 to t1 up the profile (from its first point, in the profile's own units). The surface gets a row at s0 and s1 and a
  point at t0 and t1 on straight runs and chords (its shape and shading unchanged) and leaves out the faces between, in
  the surface and its lining; a thick surface gets reveals across its thickness facing into the hole (none where the
  opening reaches an open profile's end, whose own face is left out across it: a door from the floor); the `shell`
  collision leaves the same hole, so a unit walks through a door in a made wall; `solid` collision stays whole.
  Openings that overlap, run past the surface or reach a flat or turned end are refused (`opening`). A sweep with a
  turned end gets the mirrored points as well, so its cap meets the far side with no T-junction.
- **Textures never mirrored:** a two-sided surface's back faces and a sweep's or turn's flat ends had their texture
  mirrored (the tangent frame's sign -1, read on S1's vault); their texture now runs the other way across them, so it
  reads as it does on the front (`made_shell_profile.mirrored`).
- `made_shell.py` takes the loft among its parts (`PART_KINDS`, `PART_FIELDS`, `faces_of`, `solids`) and counts a
  loft's sections' points toward the 512 a line may have; a loft's band options nest 9 deep, at the limit.
- The S3 test file's skip for a missing URB_Bar sat on a helper instead of its build test
  ([test_made_shell.py](../../tools/bake/tests/test_made_shell.py)): it now skips `ShellBuild`, and the curve tests that
  use the helper run without the install.

Checked by [test_made_shell_parts.py](../../tools/bake/tests/test_made_shell_parts.py) (new: linings facing in and
closing their ring, a thick wall with a door and a window watertight, its reveals facing into each hole, no face over
an opening, its collision's hole by point tests, a one-sided surface's bare hole, openings in a lined dome and round a
mitred corner, a turned end beside an opening with no T-junction, refusals; a loft through its sections and straight
between two, facing out and unmirrored either section order, smooth through a section and creased at a creased one,
its texture along, a nose closed at its tip, a lined loft with an opening watertight with its collision's hole, its
charts and a long one under 1,024 texels, walked under with `shell` and filled with `solid`, refusals; a loft of 60
sections too large for one mesh cut in rows meeting with the same points, normals and texture, its collision shared
out whole; a lined loft and a wall with openings built into URB_Bar by the copy tool and read back, triangles and
vertices as made, two skins, collision count, a structure's flags), the bake suite's made-shell tests, the viewer's
Shells and editor's MadeShapes tests, and the repo suite. Profile expansion is byte-identical to before for every
existing input (compared on six profiles).

Known gaps: a loft's sections are profiles with a place and turn, not free points in space, so a loft between two open
edges that do not each lie in a plane can't be written yet (the kit's `bridge` needs that); a loft has no turned ends
and its sections are never a ring; a part with `solid` collision keeps its openings closed to units; a thickness
scales with a sweep's taper and a loft's section scale, as the profile does. Nothing of this has been seen in the game.
