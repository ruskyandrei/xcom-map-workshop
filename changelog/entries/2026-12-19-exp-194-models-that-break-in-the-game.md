### EXP-194: models that break played in the game

Stage B0's trial (two baked URB_Bar maps, a model of about 21,000 triangles in three parts and a wreck made from it,
22 cases of hit points, wrecks, effects, sounds and a car-like blast) played in two hidden runs on the LWR v3 lab copy
with saving: [EXP-194](../../research/experiments/EXP-194-models-that-break-in-the-game.md), findings F-619 to F-629 in
the [register](../../research/findings-register.md), three known bugs in [KNOWN-BUGS.md](../../KNOWN-BUGS.md).

- The Build's retype to `XComDestructibleActor` with its own toughness works: the models draw, collide and give cover
  as the plain one, lose health as a game prop (the damaged state at three quarters caps at half), never break when
  indestructible, and break at 0 to nothing or to their wreck (F-619, F-620). A soldier's HE grenade damages them as
  the console blast does; no shot can target them.
- The wreck stands in the right place, size and orientation; a mirrored placement is mirrored, which settles F-491.
  Both light records draw it the same, dark and flat but lit: `light` 'none' stays (F-622).
- Leaving nothing frees the tiles but leaves the model's baked shadow on the ground (F-621, KB-120). The slab's cover is
  as forecast; the wreck's low body becomes a floor where the forecast gives low cover (F-623, KB-122).
- A save keeps it all (F-624); groups and a two-mesh model break as one (F-625; whether the second mesh blocks is
  still not told, F-580).
- Effects: the sounds play; the debris looks were too brief for the run's pictures; the fire preset is a flare whose
  looping sound restarts at a load (F-626, KB-121). The car's blast is a car's: look, sound, a can and a made wall
  broken, a soldier hurt for the full 6, burns first then explodes at the turn's change, two in a group both go off
  (F-627). A load replays the blasts' damage before the battle is set up; nobody was hurt (F-628).
- Updated: F-610 to F-618 (their open lines), F-491 (settled), F-580, the register's "Open now".
- [game-test skill](../../.claude/skills/game-test/SKILL.md): the traps of these runs (F-629): the step's latency for
  short effects and a shot in the blast's own line, tiles `aim` refuses, Long War halving `ExplodeIt`'s unit damage,
  `--` before negative numbers, Tab's round after a dash or a grenade, the top-down view's handedness, a quicksave's
  tiles read during the session, shots lost before `key 0x91` after a load, `PYTHONIOENCODING`, pods among the cases.

Checked: the runs' reports, shots and logs, read in the lab folder (nothing from the runs committed);
`run_tests.py repo`. Gaps: the debris effects' looks, a second mesh's collision, whether the car's flame plays again at
a load, the quick build, plain Enemy Within. No editor command or agent behaviour changed: this records a game check
and research notes only; an agent finds the results through the register and the known bug list.
