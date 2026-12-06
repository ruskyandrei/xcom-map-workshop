### The editor's server keeps meshes that were slow to make

- The server makes each made piece's mesh from its numbers and keeps the last 32 by those numbers
  ([generated.py](../../tools/viewer/generated.py), `Meshes`). A project with more made pieces than that pushed its
  own meshes out while it opened, so every opening made them all again: a project of 83 made pieces, ten of them
  made shapes with long rough faces (half a minute each to make), stood at "making 752 of 1219 pieces" for about two
  minutes at each opening.
- A mesh that took `SLOW` (1 second) or more to make is now kept apart from the quick ones (`slow_kept`): the most
  lately used of them, up to `SLOW_BYTES` (256 MB) together, one always. Quick meshes are kept as before (the last
  `CACHE_SIZE`), so a handle's drag still fills nothing. `Meshes.kept_mesh` is the one lookup of both.
- Checked: two new tests in [test_generated.py](../../tools/viewer/tests/test_generated.py)
  (`test_a_mesh_slow_to_make_is_not_pushed_out_by_quick_ones`,
  `test_the_slow_meshes_kept_are_the_last_used_within_their_bytes`); the `viewer` suite's `test_generated` and made
  piece tests pass. On a test server, that project opened headless in 133 seconds the first time and in 12 the
  second (it took as long every time before).
- Not done: the first opening after the server starts still makes every shape (nothing is kept on disk), and the
  page says only "making n of m pieces" while a long shape is made.
