### A placed model's baked light checked in the game (EXP-192)

The asset library's stage L3a played: three baked builds of URB_Bar (two placements of a model, a model cut into two
meshes, and a control without models), one hidden run each on the LWR v3 lab copy, the game's pictures set beside
the editor's baked and live pictures of the same views.

- [EXP-192](../../research/experiments/EXP-192-a-models-baked-light-in-the-game.md): the run note.
- [Findings register](../../research/findings-register.md): F-573 (the game lights the faces the page's baked
  picture lights), F-574 (a mirrored placement's light is not flipped), F-575 (a cut model is lit as one), F-576
  (glow 3 against glow 1), F-577 and F-578 (what the models add to the game's memory against the control), F-579 (two
  tiles under a low overhang closed in the game, stored free), F-580 (a cut model's second mesh: no cover from it,
  open), F-581 (hidden-run traps); F-480, F-488, F-490 and F-570 updated with what this run settles.
- [Known bugs](../../KNOWN-BUGS.md): KB-114 (a build's weight leaves out each placement's shadow map, about 341 KB),
  KB-115 (tiles under a placed model's low overhang are built open and the game closes them).

Checked: the runs' logs, shots and console readings, compared by brightness and colour means over matching faces;
`python -B tools/run_tests.py repo`.

Agent use: no command, API or skill text changes; this records game results only. An agent finds them in the
findings register and the known bug register.

Known gaps: the lamp post's shadow across the turret and finer shadow at a higher density were not told at the views
taken; whether a cut model's second mesh blocks on its own is open (F-580).
