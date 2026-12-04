### Posts and holding slabs in the Build, after a review of the holding floors branch (its findings 1, 2, 5, 11, 17, and the Build's part of 4 and 7)

A code review of the holding floors branch found these in the Build's posts and holding slabs; each has a test that
failed before the fix.

- **No link to a holding slab's columns** ([frac_walls.py](../../tools/bake/frac_walls.py) `neighbour_columns`, finding
  1): a copy of a map piece moved together with the donor of a made slab that holds kept its links to the slab's copy
  (`frac_columns.move_columns`' partners), naming columns the slab no longer has. The neighbour pass now drops every
  FracActorCache entry naming a holding slab, in every piece it sees. Test: `test_frac_walls`
  `HoldingSlabMovedWithItsNeighbour` (URB_Bar's facade 10 and its roof 3 moved 960 together, the roof a holding
  slab: the built package read back, no entry anywhere names the slab).
- **A post leaves the wall over a gap beside it** ([frac_wall.py](../../tools/bake/frac_wall.py) `post_seeds`,
  finding 2): a stretch between strips with no seed left was given one at its middle in each storey, dropped where
  that fell in a gap, so a strip of wall over a doorway beside a post could have no fragment. The seed now goes to the
  middle of the largest part of the stretch's storey the gaps leave. Test: `test_frac_wall` Posts
  `test_a_post_leaves_the_wall_over_a_gap_beside_it` (the fragments cover the whole solid, as with no post).
- **A piece's centre is its own** (`cells`, `in_poly`, `middle`, finding 5): in a wall with posts, a piece that a
  strip or a gap parts from its cell's seed is centred on its own middle, so Break's blasts (`made_blasts.hidden`) no
  longer take a piece 120 away from a blast of 96. Gaps on main do the same with their pieces in every made wall:
  left as it is, since a fix would change every made wall with a gap ([KNOWN-BUGS.md](../../KNOWN-BUGS.md) KB-56).
  Tests: `test_a_blast_takes_no_piece_out_of_its_reach`, and Posts' `check` now holds every fragment's centre in its
  box.
- **Storeys under the pivot** (`storey_bands`, finding 11): a post below a wall's floor was one fragment; the floors
  under it now cut it too (the floor it stands on still does not: its skirt is its first storey's). Posts' `check`
  takes the heights it expects from each test, no longer from `storey_bands` itself;
  `test_posts_under_the_pivot_are_cut_into_storeys_too`.
- **A strip with none of the solid in it** (`solid_wall`, `strip_solid`, finding 4's Build part): a strip inside a gap
  the wall's full height is dropped, so the wall is made as with none.
  `test_a_strip_with_none_of_the_solid_in_it_makes_the_wall_as_with_none`. The compiler's part (its numbers and mesh
  name) is the next change.
- **A thick mitre's strip** (`post_strips`, finding 7's Build part): a strip is first cut at a leaning end's reach,
  not its line, so a corner's strip lying past the line (two walls 80 thick: 392 to 424 on a wall ending at 384) is
  the end's post, grown to the end. `test_a_thick_mitres_strip_past_its_line_is_its_ends_post`.
- **Malformed posts refused** (`posts_of`, finding 17): false, 0, {} and null are refused, not read as none; `most`
  None asks for any count (a wall the Build cuts into pieces has its count checked piece by piece).
  `test_bad_posts_are_refused`.
- **Checked:** the bake suite's `test_frac_wall`, `test_frac_walls`, `test_made_split`, `test_made_blasts` (163 OK),
  `test_free_build`, `test_turned_walls`, `test_wall_faces_build`, `test_wall_sides`, `test_free_form`,
  `test_wall_profile` (52 OK; `OldNumbers` keeps the walls without posts byte for byte); the viewer's
  `test_generated`; the editor's posts tests. The new tests failed on the code before.
