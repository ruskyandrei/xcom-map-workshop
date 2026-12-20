### EXP-208 · Pick a raised deck from farther away

[hidden_game.py](../../tools/lab/hidden_game.py) now raises the camera and narrows the lens for distant picks,
then uses the mouse hit before tile snapping to correct the aim. Both `aim` and `goto` use this camera. The
fixed-distance grenade calculation is unchanged. The commands' `--help` and the
[game-test skill](../../.claude/skills/game-test/SKILL.md) explain how to check a pick by height. This affects
the private lab tools only. The installed editor, its `mapmaker` commands and map builds are unchanged.

[EXP-208](../../research/experiments/EXP-208-distant-deck-picks.md) reproduced the ground pick on both storeys and
then picked the ground and the deck top from the same place on lab3. [F-993 and F-994](../../research/findings-register.md)
record the result and a cutdown reading that varied on identical ground hits.
[test_hidden_game.py](../../tools/lab/tests/test_hidden_game.py) replays the game's upper picks and checks the
camera geometry, reach and missing hit fallback. Checked with `python -B tools/run_tests.py lab -k test_hidden_game`
(34 passed). No distant walk was ordered.
