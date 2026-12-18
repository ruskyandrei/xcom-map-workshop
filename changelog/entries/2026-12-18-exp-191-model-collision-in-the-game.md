### A model's filled-box collision, glow hue and joined mesh played in the game (EXP-191)

The asset library's stage L1c trial build (a model of about 21,000 triangles placed twice on URB_Bar, once turned,
mirrored and 1.5 times larger) was played in one hidden run on the LWR v3 lab copy. No code changed.

- [EXP-191](../../research/experiments/EXP-191-model-collision-and-glow-in-the-game.md): the build loads clean and
  draws whole with its joined mesh and light charts (F-486); its glow reads cyan where L1b's read near white (F-487);
  the tiles and cover tried beside both placements are those the Build stored, the forecast's cover gap included
  (F-488); a walk goes round the boxes (F-489); the game holds each mesh at about 1.39 MB, near the manifest's
  `assetWeight` (F-490). The mirror can't be seen on a left-right symmetric model (F-491, open).
- [The findings register](../../research/findings-register.md): F-486 to F-492 added; F-480, F-483, F-530 to F-533
  say what the run settled.
- [The game-test skill](../../.claude/skills/game-test/SKILL.md): three traps of hidden runs (F-492): `aim --floor`
  stays for later aims, a teleport can do nothing without a log line, and a camera change among `aim`'s steps moves
  the drawn path.

Checked: the run's report, pictures and log in the lab's out folder; `run_tests.py repo`.

Known gaps: the mirror, the tiles under the second placement's overhanging gun rail, sight and blasts, the quick and
stage builds and plain Enemy Within were not played.

Agent use: no agent behaviour or discovery changes (a game check of existing builds); the skill's new lines are read
by agents running hidden game tests.
