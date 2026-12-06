### A made shape's or ground shape's copy is shown whatever its donor was

The made shells plan's stage S0 game check (a prefab test on the blank stage) found its three made shapes drawn by
nothing: their actors were hidden. Their donor was the stage's own floor plate (CB2_MP_Blank `XComLevelActor_1`, the
donor the audits name for that map), which the stage's equipping hides (`shell.py --hide-ground`: the ground stays
stood on, the game drawing its own grid), and the copy kept its `bHidden`. Their collision was met as built.

- The Build writes `bHidden` false on the copy of a made shape or a made ground shape whose donor is hidden: a made
  piece draws a mesh of its own ([native_copy.py](../../tools/bake/native_copy.py) `show_copy`, in `clone_copies`).

Checked: `test_made_shell.ShellBuild` now builds its shapes from a donor hidden first, as the stage hides its plates,
and reads the copy back shown; the bake tests of made shapes, walls, ground, flags and cursor floors, the editor and
repo suites. Not yet seen in the game: the S0 prefab is built again for the check.
