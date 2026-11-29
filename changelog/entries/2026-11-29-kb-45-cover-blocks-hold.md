### KB-45 out: cover blocks on a cleared map stop soldiers, who go round them

KB-45 said that on a cleared map soldiers walked straight through cover blocks. They do not: the game's own path
drawing shows each move go round a block, through the nearest gap, and a soldier inside a closed ring of blocks can
be ordered nowhere. The report read the combat log's "moved N tiles", which is Long War's straight distance from
start to end, not the path walked. Nothing in the Build changes.

- [KNOWN-BUGS.md](../../KNOWN-BUGS.md): KB-45 taken out.
- [findings-register.md](../../research/findings-register.md): F-272 verified as no bug, with the save's tiles and
  links under a block (fully occupied, no floor, no link into them that a soldier takes) and an alien's JumpUp onto a
  high block's top noted, not seen.
- [The game-test skill](../../.claude/skills/game-test/SKILL.md): "moved N tiles" is the straight distance; the
  cheat manager's `DebugPaths` draws the path.
- Checked in the game: three hidden runs in the lab copy, on a cleared LSmallScout_River test map with nine blocks
  and a ring of four (quick Builds) and on the reported baked Build, with the path drawn and two tactical saves read
  tile by tile. No suite runs code that changed; the repo suite.
