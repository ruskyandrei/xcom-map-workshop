### Map maker build checks read the project as it is saved now and prove the build as they end (KB-81 fixed)

- [project_checks.py](../../tools/mapmaking/project_checks.py) `BuiltRun`, the one way every check of a map's build
  finds what it reads: the newest attempt that ended built (one whose end was not seen is settled from its package
  first), and only when it is a build of the project as saved now. The workspace's saved file is read as a build
  captures it and its SHA-256 compared with the bytes the attempt built, so a save made any way (a settings
  command, a fetch, a put, the page), with or without a run of it, makes every default check answer a conflict
  (`stale-save`) with the build to run. Before, the checks looked only for a newer run: after a settings save the
  size, build, cover and play checks read the earlier build without a word. `--build-run <run>` reads a named
  attempt only while its exact package is still in place; one of an earlier save is historical (a
  `historical-build` warning, noted as historical on its run, never the current map's).
- A check reads a copy of the package taken under the variant's guard and proven there
  ([map_runs.py](../../tools/mapmaking/map_runs.py) `copy_package`, in the workspace's `.mapmaker/checking`, gone
  when the check ends), so a build that replaces the package meanwhile changes nothing it reads. As it ends it
  proves the package and the save again (`finish`): a change meanwhile answers a conflict and notes the check
  `stale` on the attempt it read, never a pass, and the new attempt stays unchecked.
- Each answer and kept report names what it read (`data.inspected`: the run, its input, the attempt, quick or
  baked, the build's id, the variant, the revision, the project's and base map's SHA-256, the package's files,
  current or historical, the generation and intent it read and the sources' hash), and whether it covered all it
  was asked to (`data.complete`, and `complete` in the run's note: nothing skipped, so a check that ran with skips
  is not taken for whole coverage). This holds for `check build`, `check cover`, `cover map`, `cover why`,
  `check play`, `shapes check`, `check light` and `check size`
  ([build_checks.py](../../tools/mapmaking/build_checks.py), [cover_checks.py](../../tools/mapmaking/cover_checks.py),
  [play_checks_map.py](../../tools/mapmaking/play_checks_map.py), [shape_commands.py](../../tools/mapmaking/shape_commands.py),
  [weight_checks.py](../../tools/mapmaking/weight_checks.py)); `check project` names the save it read.
- A prefab test is still told by its own identity, apart from a map's attempts: `test_build`
  ([prefab_commands.py](../../tools/mapmaking/prefab_commands.py)) now also refuses a package naming another test,
  the other mode or another snapshot, and the prefab checks name the test, the prefab's revision, the snapshot, the
  build's id and the translation, and prove the test again as they end.
- The skill says when to build again and that each attempt has its own checks
  ([SKILL.md](../../tools/mapmaking/skill/SKILL.md), [checklist](../../tools/mapmaking/skill/references/checklist.md),
  [cover audit](../../tools/mapmaking/skill/references/cover-audit.md),
  [in the game](../../tools/mapmaking/skill/references/in-the-game.md)); the
  [editor contracts](../../research/editor-contracts.md) section 23 lists the manifest fields a build is proven by.
- KB-81 is out of [KNOWN-BUGS.md](../../KNOWN-BUGS.md).

Checked: the regression in [test_build_evidence.py](../../tools/mapmaking/tests/test_build_evidence.py) failed
before the change (a page save made revision 2 after the build of revision 1, and `BuiltRun` took that build with
no stop) and passes now. There, a build followed by a settings save (with its run), a fetch at the same revision
number with other bytes, a put and a page edit, each in turn, makes all eight readers answer `stale-save`; quick,
cover, then baked on one save keep their reports apart, the baked attempt starting unchecked and the quick one
refused once its package is replaced; a package replaced, and a save made, while the cover check reads leave it
`stale` and the new attempt unchecked; an earlier save is read as historical until a new build replaces its
package; a build recorded before identities were kept is `unverified-build`. Switching off the end-of-check proof,
or the current-save comparison, fails those tests. [test_prefab_commands.py](../../tools/mapmaking/tests/test_prefab_commands.py)
changes each of a test package's own fields alone. The `mapmaking`, `repo` and `release` suites (one
`mapmaking` run met a test port another program held, in a server test this change does not touch, and passed run
again alone); the `mapmaking` suite's real-game classes on a scratch workspace with `--install` (`RealBuild`: a yard
generated, built quick and run through every check command; `OnTheGame`: a build, a save, a second build replacing
the first; `RealGame`, `RealPictures`, `RealMap`).

Agent use: every build check's answer says the run, attempt, mode and revision it read and refuses a stale build
with `mapmaker build <key> --quick, then the checks again`; `mapmaker check <part> --help` gives `--build-run`;
`mapmaker runs <key>` marks the current attempt and historical checks; the skill's order of work says to build
again after a save.

Known gaps: the save and fetch cases write the workspace's file as those commands leave it, through the store and a
direct write, not by running `settings`, `fetch` and `put` against a second editor. A check's inputs beside the
build (the map's sources.json) are read as they are now and named by hash, not pinned to the attempt. A prefab test's
package is read in place and proven again at the end, not copied.
