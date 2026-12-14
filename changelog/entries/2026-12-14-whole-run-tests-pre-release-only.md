### The map maker's whole-run tests run only before a release

Five test classes of the mapmaking suite each do a whole run on a real map: a scratch workspace, an export, a headless
page and a quick build, minutes apiece. They ran whenever every suite ran, so a full run before a merge took far
longer than its other tests need.

- [run_tests.py](../../tools/run_tests.py): a new option, `--pre-release`, and its variable `XCOM_PRE_RELEASE_TESTS`
  (listed with the others in `--help`). Only the option switches these five on. A run of every suite without it skips
  them and counts them under their reason, and still runs the checks over every map of the install (`--install`),
  which are unchanged.
- The five: `OnTheGame` ([test_page_steps.py](../../tools/mapmaking/tests/test_page_steps.py)), `RealBuild`
  ([test_play_checks_map.py](../../tools/mapmaking/tests/test_play_checks_map.py)), `RealPictures`
  ([test_map_pictures.py](../../tools/mapmaking/tests/test_map_pictures.py)), and the `RealGame` classes of
  [test_prefab_commands.py](../../tools/mapmaking/tests/test_prefab_commands.py) and
  [test_project_edit_missions.py](../../tools/mapmaking/tests/test_project_edit_missions.py). Each skip says the
  option that runs it.
- The release's steps ([SKILL.md](../../.claude/skills/release/SKILL.md), step 2) run
  `python tools/run_tests.py --pre-release`, so a release is still checked by all five. The
  [README](../../README.md) lists the variable.

Checked: [test_run_tests.py](../../tools/repo/tests/test_run_tests.py) `LongerChecks` (a run of every suite tells the
suites to run the install's checks and not the whole runs; named suites neither; `--pre-release` the whole runs), the
`repo` suite, and the five classes run without the option (each skips with its reason). The five passed in the full
run made on this branch just before the change.

Known gap: between releases a change that breaks one of the five is found only at the next release's test run, or by
running `python tools/run_tests.py mapmaking --pre-release` by hand.

Agent use: no agent behaviour or discovery changes; this is how the repository's own tests are run. A coding agent
working here finds the option in `python tools/run_tests.py --help` and in the release steps.
