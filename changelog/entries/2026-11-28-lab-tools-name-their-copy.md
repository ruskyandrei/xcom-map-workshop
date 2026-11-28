### The lab tools name their game copy, and never land on the user's own by default

The lab tools took the folder Steam runs by default, and accepted any copy with a marker file as the lab copy. On a
computer where the folder Steam runs is the user's own LWR v3 copy with their campaign (which has a marker too), a
hidden run started without `--game` would run it and `lab_install.py install` would stage into it. `lab_install.py`
and `deploy_fixture.py` could be told another copy only from Python, and `send`, `goto`, `aim` and `listen` without
`--game` read the active copy's log and printed only "ok" (EXP-91).

- **Changed:**
  - [labpaths.py](../../tools/lab/labpaths.py) is the one home of the copies: `copy_kind(folder)` (switch_install.ps1's
    rule: no marker `lwr`, a marker's `copy=` value, else `lab`), `copies()` and `lab_copy(name=None)`: a copy's name
    (`lab`, `lab3`: active or parked) or its folder; with none, the folder Steam runs only while it is a lab copy, else
    a sentence naming the copies there and how to name one. A copy that is not a lab copy is refused by name and taken
    only by its folder, with a note (`copy_note`).
  - [deploy_fixture.py](../../tools/bake/deploy_fixture.py) and [lab_install.py](../../tools/lab/lab_install.py):
    `--game` on the command line; the default is `lab_copy()`. The install ledger records the copy each install went
    into, and `status` says it.
  - [hidden_game.py](../../tools/lab/hidden_game.py): `--game` takes a copy's name or folder, the default is
    `lab_copy()`; a run writes its copy into `<out>\game.txt`, which the session's commands read when no `--game` is
    given; `send` says "no line read from <log>: is that the run's copy?" when the log gave nothing and was not
    written since the run began.
  - The game-test skill's SKILL.md and SETUP.md: every run names its copy (`--game lab` or `--game lab3`), staging is
    `lab_install.py install <package> --game lab`, a test server that stages a play for a run is given `--install` with
    the lab copy's folder, and no switch is needed.
- **Checked:** `lab` (a new [test_labpaths.py](../../tools/lab/tests/test_labpaths.py) on a made-up Steam folder with
  four copies: each kind, the default with the user's copy active and with a lab copy active, by name, by folder,
  unknown names, none at all; [test_hidden_game.py](../../tools/lab/tests/test_hidden_game.py) `Sessions`: the
  session's copy from `game.txt`, the note when the log read is not the run's); `bake -k lab_install -k deploy`
  ([test_lab_install.py](../../tools/bake/tests/test_lab_install.py) `NamedCopy`: an install into a copy named by its
  folder and by its name, recorded in the ledger; with the user's copy active and no `--game`, or `--game lwr3`, the
  tools stop with the sentence and change nothing). On this computer `lab_copy()` names the user's copy and the two
  lab copies, read only.
- **Known gaps:** the PowerShell lab scripts (`LabSettings.ps1`, `patchtool.ps1`) keep their own default; they take
  `-Game`, and the game-test skill does not use them.
