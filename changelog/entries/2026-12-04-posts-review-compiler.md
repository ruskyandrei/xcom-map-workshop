### Posts worked out where the walls are, after a review of the holding floors branch (its findings 3, 4, 6, 7, 8, 9, 10)

The compiler's and the page's rule for posts at made walls' joints, twins as before
([wall_posts.py](../../tools/editor/wall_posts.py); [walls.js](../../tools/viewer/web/walls.js) `madeWallPosts`,
`heldStrips`, `endReach`, `stripSolid`), fixed where a code review of the branch found them wrong; each has a case or
test that failed before.

- **Crossings by the walls, not their frames' lines** (finding 3): two walls cross where their middle lines (half way
  between their faces) cross, strictly between both walls' ends; a wall whose faces stand off its frame's line no
  longer gets a post from a wall that passes its line but never reaches it. A footprint strip is worked out on the
  wall's middle line too. Cases: two in [free_join_cases.json](../../tools/editor/tests/free_join_cases.json), the
  walls apart (no posts) and crossed where the faces are.
- **A crossing near the ends is a crossing** (finding 10): the crossing check no longer passes over two walls with an
  end on the other's line that no join joins; it leaves only two walls the joins join, or with an end of each within
  the joins' reach (the joins' or the point rule's). Case: two walls crossing 0.8 inside both ends, their ends 1.13
  apart.
- **Order makes no difference at a point of three or more ends** (finding 9): each end asks of the ends at its point
  on its own storey, and a join counts only between two of them, so a tall wall's mitre with a wall under it no
  longer takes the posts of two walls over it, and each end's strip runs from its own end. Cases: the same four walls
  in two orders.
- **A thick mitre's post** (finding 7): `held_strips` cuts at a leaning end's reach past its line (`end_reach`: its
  lean times its faces' furthest across), not the line, so the corner's strip of two walls 80 thick is held (the
  Build makes it the end's post since the previous change). Case and the held strips' tests in
  `test_compiler_generated` and `walls_test.mjs` (a strip to 392 at a right angle's end now, where it stopped at 384).
- **A strip with none of the solid** (finding 4): `held_strips` drops a strip inside a gap the wall's full height
  (`frac_wall.strip_solid`, the Build's own test), so the wall's numbers, mesh name and bytes are as with none. Case:
  a crossing's strip inside a full-height gap; the held strips' tests.
- **A tall older wall's heights** (finding 8): an older wall taller than its look counts its pieces stacked
  ([compiler_tables.py](../../tools/editor/compiler_tables.py) `stacked_heights`, the twin of walls.js `wallTop`;
  `wall_look_storeys` moved there from made_edits.py), in the posts' rule and in `wall_joins`, which the compiler
  asks of the walls as drawn for their posts (its pieces' heights are as before, so their ends are). Case: a
  four-storey wall crossed 500 up ([wall_join_cases.json](../../tools/editor/tests/wall_join_cases.json), whose
  walls may now have any storeys); `test_a_tall_older_walls_upper_storey_crossing_gets_posts`.
- **A crossing on a cut** (finding 6; [made_edits.py](../../tools/editor/made_edits.py) `join_made_walls`,
  `cut_ends`, `along_whole`): the pieces of a wall with posts meet end to end at their cuts, as the page draws them,
  never stopping as stems at a wall through a cut, which left the post there none of the solid.
  `test_a_wall_crossing_a_cut_leaves_the_pieces_their_post`. A wall with no posts keeps its pieces' ends as they
  were, so it builds as before.
- The case harnesses (`test_compiler_free`, `test_compiler_generated`, `shared_cases_test.mjs`) read a wall's
  openings and storeys and a case's `held`, each wall's posts cut to its solid, in both suites.
- **Checked:** the editor suite (537 OK), the node suite (64 files), the repo suite. The new cases and tests failed on
  the code before.
- **Known gaps:** a long wall with no posts crossed exactly at one of its cuts is still made as two walls stopping at
  the crossing wall's faces, where the page draws it whole (as on main; the crossing wall fills the gap).
