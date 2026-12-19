### EXP-193: game materials by name on made pieces played in the game

Stage M2's trial (a baked URB_Bar with 22 made pieces, each case beside a twin in its look's own materials) played in
one hidden run on the LWR v3 lab copy with saving:
[EXP-193](../../research/experiments/EXP-193-game-materials-by-name-on-made-pieces.md), findings F-597 to F-605 in the
[register](../../research/findings-register.md), and the "Materials on made pieces" section of
[asset-library-support.md](../../research/evidence/asset-library-support.md) moved to played and failed.

- A ground material, a prop's masked sheet, three building bricks and the map's inside wall material drew and lit on
  made walls as their twins, world-mapped across a join without a seam (F-598); dirt on a made floor was walked on and
  stucco on a ground shape kept its low cover (F-604).
- A material without the static lighting usage drew the engine's default checker, and the log named it (F-597): the
  fitness rule's refusal is right.
- A named slot with the donor's destroyed material left turned the whole wall into the donor's look at its first break
  (F-599); with its entry written as the twin or left empty the named look stayed round the hole, the two not told apart
  (F-600). Everything survived a save and a reload (F-605).
- Updated: F-590, F-592 to F-596 (their open lines), the register's "Open now".
- [game-test skill](../../.claude/skills/game-test/SKILL.md): two traps of the hidden runs' camera (`SetCameraYaw` is
  not a compass yaw; a close `ViewLocation` camera cuts walls) and the fog's return after a load.

Checked: the run's report, its shots and its log, read in the lab folder (nothing from the run committed);
`run_tests.py repo`. Gaps: what a break's inside faces draw (F-601), whether a made floor lying on the ground breaks
(F-603), the building cut-down with a named material (F-602), the quick build, plain Enemy Within. No editor command
or agent behaviour changed: this records a game check and research notes only; an agent finds the results through
the support table and the register.
