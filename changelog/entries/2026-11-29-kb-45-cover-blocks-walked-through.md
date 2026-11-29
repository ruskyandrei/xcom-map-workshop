### KB-45 and F-272: on a cleared map soldiers walk through cover blocks

Registered, not fixed. On two cleared maps, cover blocks under scenery with no collision of its own (train cars, a
pine) gave cover and refused a destination, and soldiers ordered past them walked straight across their tiles; a
boxcar copied from URB_Trainyard was crossed the same way. Only the locomotive stopped a soldier.

- [KNOWN-BUGS.md](../../KNOWN-BUGS.md): KB-45, with no workaround but a piece that collides by itself.
- [findings-register.md](../../research/findings-register.md): F-272 (open), with the runs' readings and what is
  left to read.
- Checked in the game: four hidden runs in the lab copy on baked Builds of two projects, blocks inside the tile
  lines and on them. The cause was not read from the packages.
