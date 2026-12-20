### EXP-205: the closing test map in the game

The asset library plan's closing test map (a walled desert yard on a New map from five imported models and five
materials made from pictures, built baked) played in one hidden run on the LWR v3 lab copy with a quicksave and a
load: [EXP-205](../../research/experiments/EXP-205-the-closing-test-map-in-the-game.md), findings F-873 to F-883 in the
[register](../../research/findings-register.md).

- Passed: it loads from its README's two ini lines with its own landing, sand everywhere and a daylight dome, no black
  horizon (F-873); the game's pictures at the kit's two angles match the editor's Game look, differences listed
  (F-874); the arch is walked through both ways and under, with high cover from both legs (F-875); the trees' trunks
  collide from their boxes written by hand and all four crown tiles are walked onto (F-876); every cover tile is the
  offline read's (F-877); the five models' baked light shows no smudges at chart edges (F-878, F-745's fix seen);
  the band fitted once (teal about 37 units), the plaster's colour, the hard ground edges (F-879); the sandstone's
  blocks lit on their top edges (F-880); the save and load keep it all (F-882).
- Failed: the low wall's break draws its two cut faces pure black, and the plaster wall's upper part hangs over its
  hole (F-881): [KNOWN-BUGS.md](../../KNOWN-BUGS.md) KB-158 added.
- Unclear: the plaster's and the sand's normal maps' direction; a thin dark line on a corner of the arch's leg (F-878).
- [game-test skill](../../.claude/skills/game-test/SKILL.md): staging an independent map by its README's lines, the
  yaw on this map, and the hidden interface hiding the load list (F-883). The register's "Open now" gains F-881.

Checked: the run's report, shots, logs and the save's tile listing, read in the lab folder (nothing from the run
committed); both ini files of the lab copy put back and hashed equal to their copies; `run_tests.py repo`. Gaps: plain
Enemy Within, the quick build, the intro itself, where Long War puts its pods. No editor command or agent behaviour
changed: this records a game check and research notes; an agent finds the results through the register, the bug
list and the skill's new lines.
