### Made ground: a loft collides as land

For the made shells S8 high ground's second version, whose faces are lofts round their tops through a profile a
corner (each block of the face its own lip, lean and foot): in collision mode 'land' (the ground role's) a loft had no
collision at all, so such a face was drawn with nothing behind it but its top's block.

- [made_shell_land.py](../../tools/bake/made_shell_land.py): a loft of an open line collides as a sweep's face does:
  its line simplified to `LAND_PROFILE` alike in every section (a point kept in all where any section keeps it), its
  rows by the collision's tolerance (one between two creased sections), a convex piece under each stretch between two
  rows down to the part's lowest point; a loft of a closed line is filled (made_shell_loft's 'solid').
  [made_shell.py](../../tools/bake/made_shell.py) passes the shape's skins and tolerance on, which the loft's rows
  take their distances along from.

Checked: a new bake test in [test_made_shell_ground.py](../../tools/bake/tests/test_made_shell_ground.py) (a face
lofted round a square top, its corners' profiles alternating: it collides, within 9 of the drawn face on its lip and
cliff, and nothing past its foot), the made shell ground tests.
