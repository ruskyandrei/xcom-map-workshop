### Posts at made walls' joints, worked out by the compiler (the holding floors plan, Part D, P1 to P3 and P5)

Where separate made walls meet, each is to keep a strip of itself by the joint that no blast breaks in battle, so a
blasted building leaves posts standing under its floors. This change works the strips out and hands them to the
Build; the Build's part (cutting the wall at them and holding them) is the next change.

- **The rule** ([wall_posts.py](../../tools/editor/wall_posts.py), new; its twin walls.js `madeWallPosts`,
  `heldStrips`, `solidSpan` in [walls.js](../../tools/viewer/web/walls.js)): a strip is a stretch of a wall along its
  own frame, 32 long (D8). At an L corner (the older form's corner and butt, the free form's mitre) each wall's runs 32
  from where the two walls' outer faces cross, an L 32 by 32 outside; at a T the stem's runs 32 from the far face of
  the wall it meets, which gets one round the stem's footprint (32 wide, or the footprint where wider), as does a wall
  in line with it there; two walls crossing between their ends (at 30 degrees or more; a new check, the joins list no
  crossings) each get one round the other; three or more ends at a point with no join among them each get one 32 from
  the point (D7). None end to end, at free ends, against the map's own walls, or between a split wall's pieces.
- **The compiler** ([made_edits.py](../../tools/editor/made_edits.py) `join_made_walls`, `joint_posts`,
  `piece_posts`, `posts_field`): the strips are worked out on the walls as drawn (a wall the Build cuts into pieces is
  one, so its cuts get none and a strip across a cut is shared by the pieces) and each copy gets those its solid holds
  as `posts` in its numbers, beside its `ends` (an older wall's request goes to version 2, as with ends). The project's
  `generated.posts: false` turns a wall's own off (D9; the walls it meets keep theirs); true is dropped with a note, as
  is the field on any other kind, and any other value leaves the record out; `posts` in a project's wall numbers is
  malformed (the Build's field). Notes: `wall-posts` for each wall with posts, `wall-post-short` for a gap that reaches
  into one (P5).
- **The cases** ([wall_join_cases.json](../../tools/editor/tests/wall_join_cases.json),
  [free_join_cases.json](../../tools/editor/tests/free_join_cases.json)): every case's posts, and new ones for
  crossings (at a right angle, at 60 degrees, at 20 degrees: none), a stem against a thick wall and a wall with its
  posts off; both twins pass them.
- [ARCHITECTURE.md](../../ARCHITECTURE.md) names the new module; [structure.json](../../tools/repo/structure.json)
  lists it with the compiler's families (it does not import the compiler).
- **Checked:** the editor suite (534 tests: the cases, `PostsTests` for the field, the notes, a cut wall's pieces and
  a crossing, `test_made_walls_that_meet_carry_their_end_styles` now with the corner's posts), the node suite
  (`shared_cases_test.mjs`, `walls_test.mjs`'s held strips), the repo suite.
- **Not yet:** the Build makes no posts from the strips (they change the mesh's name only) until the next change.
