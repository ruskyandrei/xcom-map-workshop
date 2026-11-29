### KB-43 and F-270: copies of a piece that collides with nothing closed their tiles until their flags were off

Registered, not fixed. Copies of LAbductor_FarmOutskirts's corn scenery with no flags took no path in the game; with
walking, cover, sight and mouse all off they are walked, though the compiler's `flags-no-collision` note and the
Flags section say the flags change nothing on such a piece.

- [KNOWN-BUGS.md](../../KNOWN-BUGS.md): KB-43, with the four flags as the workaround.
- [findings-register.md](../../research/findings-register.md): F-270 (open), with both runs' readings and what is
  left to read.
- Checked in the game: two hidden runs in the lab copy on baked Builds of one project, the copies' flags the
  difference that matters; the cause was not read from the packages.
