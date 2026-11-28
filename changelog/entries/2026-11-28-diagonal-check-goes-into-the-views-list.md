### The diagonal browser check reaches its row of the Views list as a hand does

The `diagonal` check (the `--all` run `editing`) moved the pointer in a straight line from the Views button to the
Diagonal cover row. Since the list stands beside its button (24 November), that line runs down the rail under the
button before it reaches the list, and the list is let go there; the check failed on the unchanged page too. The
page is as meant: the list shows while the pointer is over its button or the list, as the rail's other lists do.

- **Changed:** [browser_diagonal.py](../../tools/viewer/tests/browser_diagonal.py) moves the pointer across into the
  list at the button's height, then down to the row.
- **Checked:** `--only diagonal` passes on a test server (it failed before, on this tree and on main's page alike);
  the `editing` run's other checks after it (`select-kind`, `flags-gate`, `prepare-routes`) pass.
