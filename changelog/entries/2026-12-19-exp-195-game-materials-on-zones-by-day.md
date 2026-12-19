### EXP-195: game materials named on zones, built by the project format, played by day

Stage M2's second half (a baked URB_TruckStop_M2bTrial built by the editor's own Build from a schema 24 project with a
schema 12 prefab, each case beside a twin) played in one hidden run on the LWR v3 lab copy with saving:
[EXP-195](../../research/experiments/EXP-195-game-materials-on-zones-by-day.md), findings F-780 to F-789 in the
[register](../../research/findings-register.md).

- Every named zone drew and lit as its twin by day: wall faces and a crown trim, a roof's top, a building wall's
  outside, a prefab's wall and ground block; the log named no trial material (F-780). Faces and crown kept their look
  round a hole, twice on one wall (F-782); a roof broke keeping its brick (F-784).
- A break's inside faces draw flat black on every made wall, a material named on them included (F-781): the zone stays
  off the offer; [KNOWN-BUGS.md](../../KNOWN-BUGS.md) KB-146.
- A raised floor broke from below and above as its twin's and dropped the soldier on it (F-784); every floor top in the
  made rooms drew black from above, the twin's too, so a named top round its hole was not seen (F-783, KB-145).
- A building's wall with grass and a prop's sheet cut down as its twin room's and gave full cover (F-785, F-787);
  everything survived a save and a reload (F-788). One twin wall broke further than the named one under blasts that
  were not the same (F-786, unclear).
- Updated: F-601, F-602, F-603, F-650 to F-654 (their open lines), the register's "Open now", and the "Materials on
  made pieces" table of [asset-library-support.md](../../research/evidence/asset-library-support.md).
- [game-test skill](../../.claude/skills/game-test/SKILL.md): a camera change inside `aim` loses the cursor, roofs
  are drawn only for a cursor on the top storey, and `aim --floor 1` as a probe of an open floor tile (F-789).

Checked: the run's report, its shots and its log, read in the lab folder (nothing from the run committed);
`run_tests.py repo`. Gaps: the drain pipe's sheet on a room's inside, a named floor top round its hole (KB-145), the
quick build, plain Enemy Within. No editor command or agent behaviour changed: this records a game check and research
notes only; an agent finds the results through the support table and the register.
