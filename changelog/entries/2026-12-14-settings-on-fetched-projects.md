### Settings save a fetched project without a base and say truly what they kept (KB-83)

- [map_settings.py](../../tools/mapmaking/map_settings.py): `settings sound` and `settings time` classify the map
  before changing it, by the rule generate shares ([map_ownership.py](../../tools/mapmaking/map_ownership.py)). A
  project of the user's (fetched, published, a transfer pending) takes the setting in its working copy alone, even
  where an old base lies in its folder; a map `new` made has its base checked before the save (one missing, unreadable
  or of another project stops the command, `owner-unknown`, before anything is saved) and keeps the setting in it:
  only the command's own fields (`backgroundSound`; `sun` and `atmosphere`), no longer every top-level field the save
  changed. The project is read from its file before the change (its revision is the one the save sends) and again
  after it, and the save is kept in a run (before.json and the very file after), so `runs`, compile and build see it.
  `keptInBase`, `saved` and `owner` are in the answer. map.json's `settingsSaved` now records the save's SHA-256 when
  the project before it was a state the workspace's commands left, which is what generate compares.
- A local step that fails after the save (the run, map.json's record, the base) is an error of its own: the answer is
  partial (exit 1, `data.partial` with the saved revision and the steps not done) and its next step is the same
  command again. Run again, it finds the project set already, saves nothing and does the steps left: the base is
  brought up to the save, and the save is recorded as the workspace's own when its run proves it (the project is the
  run's before.json with only the command's fields changed). `settings time` with the project at that time already no
  longer opens the page.
- The skill ([SKILL.md](../../tools/mapmaking/skill/SKILL.md),
  [light-weather.md](../../tools/mapmaking/skill/references/light-weather.md),
  [missions.md](../../tools/mapmaking/skill/references/missions.md),
  [published-projects.md](../../tools/mapmaking/skill/references/published-projects.md)) and both commands' help say
  where a setting goes on each kind of map and what a partial answer asks for.
- KB-83 is out of [KNOWN-BUGS.md](../../KNOWN-BUGS.md).

Checked: the review's case as a regression ([test_map_settings.py](../../tools/mapmaking/tests/test_map_settings.py)
`Classified`): a project fetched cold, with no base, given another background sound. Before the fix the command saved
revision 2 and then ended with exit 4, saying the map has no cleared base and naming `mapmaker new`; now it ends ok at
revision 2 with `keptInBase: []`, a run holding the save, no base written, and `diff <key>@baseline <key>` gives the
sound alone. The same class runs sound and time on a fetched, a published (its old base untouched) and a new map; a
setting already made (nothing saved, no run); a missing, unreadable or other project's base (nothing sent); a revision
moved between the read and the save (a conflict, nothing saved, the base and map.json untouched); and a failed second
write (the base, then map.json's record) reported as partial and finished by the same command with one save in all.
[test_settings_transfer.py](../../tools/mapmaking/tests/test_settings_transfer.py), on two real editor servers,
fetches a project the user changed, sets its sound and puts it back: the editor holds the sound and the user's
mission. [test_map_generator.py](../../tools/mapmaking/tests/test_map_generator.py) runs `settings sound` between two
generations (kept, no change by hand) and after a change by hand (still refused). The `mapmaking` and `repo` suites
pass.

Agent use: `mapmaker settings sound --help` and `mapmaker settings time --help` say where the setting goes and what a
partial answer asks; the answer's `data.owner`, `data.keptInBase`, `data.saved`, `data.partial` and the `working-copy`
note say what was done, and the skill's light, mission and published-project pages say the same. Exercised through
`mapmaker.main` against a stand-in workspace server with the editor's own project store, and against two real
servers.

Known gaps: the transfer test does not compile the project (its made-up game has no library); compile reads the run
the settings save keeps like any other. A save whose run could not be written can't be proved the workspace's own
afterwards, so the next generation treats it as a change by hand and stops.
