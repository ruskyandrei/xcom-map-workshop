### EXP-206: the closing test map's breaks and the arch's corner after stage D2

The closing test map rebuilt with stage D2's two bake fixes, and D2's control trial (a New map with its height fog
on), each played in one short hidden run on the LWR v3 lab copy:
[EXP-206](../../research/experiments/EXP-206-the-closing-maps-breaks-and-the-arch-after-d2.md), findings F-900 to F-907
in the [register](../../research/findings-register.md).

- Passed: the arch's corner line is gone from both cameras, and the thin dark lines on the made walls' crowns with it
  (F-900; F-886 now verified); the low wall's cut faces still draw pure black, as D2's offline read said (F-902); the
  plaster wall's dark face is its lit cut face and the beige was the other piece's face toward the yard (F-903).
  EXP-205's four angle pictures at its numbers differ only in the units and those lines.
- Unclear: on the trial two low walls lost their whole far part, so their sun-turned cut faces were not read (F-905).
- Seen: a New map's height fog lifts an unlit cut face only to a flat (15, 14, 14) and tints the horizon olive-yellow
  (F-904); the sun on both maps stands on the +x, +y side (F-901).
- [KNOWN-BUGS.md](../../KNOWN-BUGS.md): KB-158 reworded by what the run saw (the fog's weak lift, the coping-as-trims
  workaround not shown); KB-161 added: a coping laid as its own made wall stays in the air when the wall under it
  breaks (F-906). The register's "Open now" entry of F-881 and the statuses of F-878, F-881 and F-884 to F-887 updated.
- [game-test skill](../../.claude/skills/game-test/SKILL.md): `RemoveLookAt` alone leaves the camera on the place
  pictured; `key TAB` round to the soldier before the next `aim` (F-907).

Checked: the runs' report, shots and logs, read in the lab folder (nothing from the runs committed); both ini files of
the lab copy put back and hashed equal to their copies; `run_tests.py repo`. Gaps: the coping's shade on a sun-turned
cut face in the game; plain Enemy Within; the quick build. No editor command or agent behaviour changed: this records a
game check and research notes; an agent finds the results through the register, the bug list and the skill's new line.
