### Posts in the editor's meshes and outline, after a review of the holding floors branch (its findings 12, 15, 17)

- **A long wall's strips counted piece by piece** ([generated.py](../../tools/viewer/generated.py) `wall_numbers`,
  `check_piece_posts`, `Meshes.fracwall`; finding 12): the mesh server refused a long older wall whose strips came
  to more than 64 on the whole, though the Build takes each of its pieces' (16 tiles) on its own, as the compiler
  gives them; the whole's strips are now checked for their form, and their count piece by piece after the cut.
  `frac_wall.posts_of` takes `most` (None: any count) for it, and says a long list's count rather than every strip.
  Test: `test_generated` `test_a_long_walls_strips_are_counted_piece_by_piece` (a wall 70 tiles long with 65 strips
  drawn; a 4-tile wall with 65 refused).
- **Malformed posts refused by the mesh server** (`free_numbers`, finding 17): a free-form wall's posts false, 0, {} or
  null, which a long wall's pieces' share passed over, are refused on the whole, as an older wall's are
  (`frac_wall.posts_of`, the previous changes). Test: `test_the_numbers_are_kept_in_one_spelling`.
- **The outline is the posts as built** ([walls.js](../../tools/viewer/web/walls.js) `postBoxes`, `outlineReach`;
  [made_handles.js](../../tools/viewer/web/made_handles.js) `updatePostOutlines`; finding 15): a picked wall's post
  outline was its strip through the whole height, through an open doorway too, and at a leaning end the strip before
  the Build grows it. It is now the boxes the posts' fragments fill as the Build makes them: the strip grown to a
  leaning end and leaning with it (its reach from the look's outline as the catalogue holds it, the Bar's faces and
  trims for the Bar's look: `frac_wall.reach_of`'s for every catalogued look), cut at the wall's gaps beside, over and
  under them; one box a solid part, its storeys not parted. Test: `walls_test.mjs` (a doorway through a strip, a strip
  inside a full-height gap, a right angle's, two 80-thick walls' and a 45-degree corner's leaning ends, the same strips
  `test_frac_wall`'s Posts holds the Build to).
- **Checked:** the viewer's `test_generated`, the node suite (64 files), the bake suite's `test_frac_wall` Posts; the
  browser checks `walls` (the police station) and `made-break` (URB_Bar) on a test server.
- **Known gaps:** the outline reckons a face showing another side or look as the wall's own look's for a leaning
  end's reach.
