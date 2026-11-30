### A play started beside another open game keeps a lab copy's own settings

While another copy's game is open, Play in game starts the install's own XComEW.exe, round Steam. For a lab copy
(its XComLab-copy.txt marker) that start now adds what the lab's launch-option wrapper adds on a start through
Steam: `-nohomedir`, unless the marker says `nohomedir=false`, and the marker's `args=` lines. Before, such a play
ran with the profile, options and settings of Documents in place of the copy's own, which showed as a game that
behaved unlike the copy (no over-the-shoulder aiming camera) and a log under Documents.

- [tools/viewer/gamelaunch.py](../../tools/viewer/gamelaunch.py): `marker_arguments`, added to the command of a
  start beside or direct; the module's notes say what such a start does not pass on.
- [tools/viewer/tests/test_play.py](../../tools/viewer/tests/test_play.py): the command for a marked copy (with
  arguments, with `nohomedir=false`, with an empty marker), and Steam's command unchanged.
- [research/findings-register.md](../../research/findings-register.md): F-286.
- Checked: the viewer suite's play tests. Not started in the game.
- Known gap: launch options a user set in Steam by hand are not passed on a start round Steam.
