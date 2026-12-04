### Made ground: a loft's land collision is a few hulls, not a piece a stretch a section

The loft's land collision as first made (a piece under each stretch of its line between each two sections) gave the
made shells S8 high ground's second version 4,088 collision elements: its faces are lofted through a section every
16 units round the tops, each section its own profile.

- [made_shell_land.py](../../tools/bake/made_shell_land.py): a loft of an open line keeps only the sections the
  straight lines between its neighbours can't stand in for within the collision's tolerance (`_kept_sections`, point
  for point), and makes one convex piece between each two kept: their points and those points' feet at the part's
  lowest point. A face's hollows and undercuts are filled, as the game's own five or so hulls a plateau fill theirs.
- **Result:** the high ground's collision comes to 202 elements (the first version's 382).

Checked: the loft collision bake test in [test_made_shell_ground.py](../../tools/bake/tests/test_made_shell_ground.py)
(still within 9 of the drawn face on its lip and cliff; a straight face with a section every 16 one piece, the same
turned at its middle two), the made shell ground tests.
