### Posts at made walls' joints, made by the Build (the holding floors plan, Part D, P4 and P6)

The compiler's strips (the previous change) now become posts in the Build: the wall is cut at each strip and the
strip's fragments stand in battle whatever reaches them, as the game's own column cores do.

- **The wall** ([frac_wall.py](../../tools/bake/frac_wall.py) `solid_wall`, `posts_of`, `post_strips`,
  `post_seeds`, `beside_strips`, `post_cells`, `post_fragments`): the strips are cut to the solid (a strip under 1
  unit is none, one within 1 of an end reaches it, one within a leaning end's reach grows to the end); the cells are
  cut at the strips' edges, so none crosses one, and each strip is made of storey-high fragments cut at the wall's
  gaps as cells are. Those fragments are saved not destroyable (L2) and marked `post`. The older form, the any-look
  path and the free form all take them; a wall whose strips clip to nothing is made as one with none.
- **In battle** ([frac_walls.py](../../tools/bake/frac_walls.py) `columns`, `turned_columns`, `made_columns`,
  `add_walls`, `check`): a post's fragments are listed in no damage column (L1: the game takes a fragment's health only
  through its columns), so no blast breaks them; the Build's record counts them (`posts`); `posts` comes with request
  version 2 and is checked.
- **Split walls** ([made_split.py](../../tools/bake/made_split.py) `piece_posts`): each piece gets the strips it reaches,
  in its own frame; a strip across a cut is in both pieces.
- **The editor's Break** ([made_blasts.py](../../tools/bake/made_blasts.py) `hidden`): a blast knocks no post out (D10).
- **The page's meshes** ([generated.py](../../tools/viewer/generated.py) `wall_numbers`): a wall's numbers may carry
  `posts`, checked as the Build checks them, so the editor draws a wall's cells as the Build makes them.
- **Checked:** the bake suite's wall files (`test_frac_wall` Posts: strips cut and held, same mesh with none left, a
  gap through a post, merging and snapping, free walls with a leaning end, a measured look, bad posts;
  `test_frac_walls` posts in no column, the joined walls' copies with posts; `test_made_blasts`, `test_made_split`;
  `test_free_build`, `test_turned_walls`, `test_wall_faces_build`, `test_wall_sides`, `test_free_form`,
  `test_wall_profile`: 52 OK), the viewer's `test_generated`; build_outputs.py's 14 inputs recorded before the
  compiler's change and after this one and compared: only the input with joined made walls (bar-flags, a room)
  differs, by its walls' posts in their numbers, its `wall-posts` note and its package; every other input's package
  and records are the same (its manifest names one more tool, wall_posts.py).
- **Not yet:** the page draws no outlines and has no tick (the next change); not seen in the game.
