### The game-test skill names three traps of a load on the LWR v3 lab copy

[EXP-190](../../research/experiments/EXP-190-placed-models-in-the-game.md) met three traps in one hidden run with a
save and load ([F-485](../../research/findings-register.md#rendering)); the
[game-test skill](../../.claude/skills/game-test/SKILL.md) now says each where it belongs:

- Starting: Long War turns the console off again when a save is loaded, so `key 0x91` goes after every load's wait
  too, before any console or `shot` step.
- Playing, put a soldier somewhere at once: a teleport that reveals a pod leaves the camera on the pod; `key TAB`
  round to him again before the next `goto` or `aim`.
- Save and load: Load Game can open on another game's tab; `key Q` and `key E` change tabs until the shot shows the
  run's `QUICKSAVE`.

The register's F-480 also says now that its baked map build was played in EXP-190 (the materials group, the sRGB
mask and the role properties drew rightly, F-481), and what is left.

Checked: `python -B tools/run_tests.py repo`.

Known gaps: none; `hidden_game.py` still does not press `key 0x91` itself.

Agent use: agents running game tests read the skill; no `mapmaker` command or editor behaviour changes.
