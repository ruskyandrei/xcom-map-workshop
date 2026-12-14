### Every map maker build is an attempt with a run of its own, its package proven field by field (KB-81, two of its three failures)

- [map_runs.py](../../tools/mapmaking/map_runs.py): `mapmaker build` reads and hashes the saved file's bytes as
  the editor's own store captures them (`saved_file`, now `current_save` over
  [ProjectStore.capture](../../tools/viewer/projects.py)), then makes a run for that one attempt (`attempt_run`),
  even when the bytes are those of the last build: it names its input (the save's run), keeps those very bytes as
  its snapshot (`keep_saved`: raw evidence, never a document read back and written again), the compile it stands
  on and the generation whose files name its pieces, and copies no check's outcome. A baked build of a save the
  quick build was checked on had taken over that run and its cover status; it now starts unchecked, and the quick
  attempt keeps its own manifest and reports.
- The build's request and outcome are kept on its run as it goes: the quick job's attempt, the baked request's
  id, queue and expected revision, the row it was given (a row put in its place is another build) and the attempt
  the queue gives it (one started again is noted). A failed, refused, replaced or timed-out build stays listed
  with its state; one that timed out is settled later from its package (`settle`) when that package proves to be
  its build.
- A package is recorded as the attempt's build only when its manifest, read under the variant's guard with every
  file checked, names that attempt's build of those bytes, field by field (`identity_problems`): the project's id
  and revision, the SHA-256 of the bytes it captured, the base map and its digest, the variant, the attempt, quick
  or baked, the build's id where the job or queue row named it, and the map picture the project names (a picture
  the Build left out is a warning with its note). A different value is a conflict (`stale-build`); a required
  field not named is `unverified-build`, never taken. Before, a manifest with another project hash and another
  base-map digest was accepted. `package_of` proves the same identity again for every later read; a run recorded
  before (a build with no identity) is unverified, its reports still readable, and a new build is the way on.
- `mapmaker runs <key>` lists each save's run and each attempt apart: quick or baked, the attempt, how it ended,
  the save's run it came from, its own checks, the newest quick and newest baked build named on their own lines,
  and `[current]` on the save as it is now and the attempt whose package is in the builds folder for it. A check's
  note says whether it covered all it was asked to (`complete`: nothing skipped).
- [project_checks.py](../../tools/mapmaking/project_checks.py) `BuiltRun` takes the newest attempt that ended
  built, its generation and pasted pieces through its input run.

Checked: the regressions in [test_build_evidence.py](../../tools/mapmaking/tests/test_build_evidence.py) failed
before the change (the baked build's run was the quick build's own, `'20261214-095059' == '20261214-095059'`; a
manifest naming other project bytes, and one naming another base-map digest, built with no stop) and pass now;
each identity field changed alone, and each required one left out, is refused there, and the map picture's three
cases; [test_map_runs.py](../../tools/mapmaking/tests/test_map_runs.py) covers raw snapshots, attempts beside the
save's run, a replaced or restarted queue row, a job that captured other bytes, an unverified manifest, settling a
timed-out attempt, an old run's build read as unverified and the `runs` listing. The stand-in builds name the
captured bytes' SHA-256 as the editor's do ([spine_fixtures.py](../../tools/mapmaking/tests/spine_fixtures.py)
`write_package`, `built_attempt`). The `mapmaking` and `repo` suites.

Agent use: `mapmaker build --help` says each build is an attempt with its own checks and what proves its package;
`mapmaker runs <key>` shows the quick and baked attempts apart with their states and checks. A refusal answers
`stale-build` or `unverified-build` with the build to run again.

Known gaps: KB-81 stays open for its third failure, a check of a build made before the last save; the next change
reads the current save before reporting. A queue request whose answer was lost twice is kept as requested, with no
attempt to settle it by.
