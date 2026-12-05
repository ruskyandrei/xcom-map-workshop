### Runs R2 and R3 partly played; a hold area's words say EXALT takes it

[EXP-55](../../research/experiments/EXP-55-moved-capture-point.md) and
[EXP-124](../../research/experiments/EXP-124-moved-array.md) were played on the LWR 2.x lab copy until the plan's runs
were cut to three on LWR v3: a moved hold area held, was hacked by EXALT and set its waves going; a moved array was
hacked at its new place and the operative started on the ground. What they did not reach goes into EXP-125 and
EXP-126. What R2 showed is added to F-334 in the [register](../../research/findings-register.md), and the game-test
skill has the hold area's rule (EXALT takes it, a soldier blocks it, teleports don't count).

- [mission_edits.py](../../tools/editor/mission_edits.py): `mission-capture` said no soldier could stand in a hold area
  "to capture it"; it says now that no unit can stand in it, so EXALT can't take it and the squad can't block it.
- [missions.py](../../tools/viewer/missions.py) `wave_set_words`: the sets a data recovery's hold areas start are "After
  EXALT takes the first hold area" and "the second", not "the transmitter" and "the data relay" (the script's names,
  which the game's objectives don't use); [wave_set_cases.json](../../tools/viewer/tests/wave_set_cases.json) with it.

Checked: the runs' shots (the encoder in its new place with its border, array 4 at its new place); the editor
suite's stream tests and test_wave_sets.
