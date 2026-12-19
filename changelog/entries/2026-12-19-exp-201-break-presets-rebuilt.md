### EXP-201: the break presets rebuilt, and a burnt car after a load

Stage B1b's trial (one baked URB_CommercialStreet map by day, built by the Build from a scratch library: the sparks,
rubble rebuilt, splinters and glass effects beside game props that play the same templates, the small blast counted
from the model's sides with two soldiers and two cans by it, a burnt-first model beside the map's own car) played in
one hidden run on the LWR v3 lab copy with saving:
[EXP-201](../../research/experiments/EXP-201-break-presets-rebuilt-and-a-car-after-a-load.md), findings F-737 to
F-739 and F-762 to F-766 in the [register](../../research/findings-register.md).

- The small blast reaches what it says and no further: a soldier 28 inside it hurt, one 43.6 outside not, a can inside
  broken, one outside whole (F-738).
- The sparks preset shows orange sparks and dark chunks in the blast's frame (F-739). Glass is seen and its sound heard
  once in three listens; splinters is seen but its sound was not caught in three listens while the game's bench's was
  (F-763). The rubble rebuilt draws many chunks, burning sparks and small fires, and only two small dust puffs where
  the game's planter draws a cloud (F-762). The fire preset as before.
- The map's own taxi, burnt and blown beside a burnt-first model, relit after the load with it, its loop and blasts
  replayed alike: KB-136 is the game's behaviour ([KNOWN-BUGS.md](../../KNOWN-BUGS.md) updated, F-737).
- Updated: F-714, F-716, F-717, F-724, F-726, F-727, F-729 to F-735 and the register's "Open now".
- [game-test skill](../../.claude/skills/game-test/SKILL.md): `slomo` does not slow Long War's game, `set WorldInfo
  TimeDilation` does; sounds run in real time; the camera stays behind after a teleport until the soldier is
  reselected (F-764, F-765).

Checked: the run's report, shots and logs, read in the lab folder (nothing from the run committed);
`run_tests.py repo`. Gaps: the splinters' sound, the circuit panel's own sparks pictured, the rubble's dust against the
planter's, the quick build, plain Enemy Within. No editor command or agent behaviour changed: this records a game check
and research notes; an agent finds the results through the register, the known bug list and the skill's new lines.
