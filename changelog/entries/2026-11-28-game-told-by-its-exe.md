### A game started from a renamed copy of its exe is seen running (KB-7 out)

Every check of whether XCOM runs started from the process name `XComEW.exe`, so a game started from a copy of the
exe named `XCOMLauncher.exe` (a way some players skip the launcher, F-84) was never asked for its path: Game maps and
Play in game allowed installs and Undo while it ran, and a play's kept config could be put back too early.

- **Changed:**
  - [procs.py](../../tools/viewer/procs.py) is the one home of the question: `is_game_image(path)` (named
    `XComEW.exe`, or a copy of the `XComEW.exe` beside it: the same size and first 64 KB, kept by the files' sizes and
    times so the play's 3-second watch reads them once), `game_running(folder=None)` and
    `game_running_elsewhere(folder)`. A launcher, the real one (1.2 MB) or the lab's stand-in (4.6 KB), is no copy of
    the game's 27.8 MB, so no list of launcher names is needed. Only a few candidates are asked for their path, as
    before: `XComEW.exe`, `XCOMLauncher.exe` and, for an install, the exe names in its `XEW\Binaries\Win32`.
  - [installs.py](../../tools/viewer/installs.py) `game_running`,
    [deploy_fixture.py](../../tools/bake/deploy_fixture.py) `game_running` and
    [gamelaunch.py](../../tools/viewer/gamelaunch.py) `other_game_running` ask it;
    [hidden_game.py](../../tools/lab/hidden_game.py) drops its own `tasklist` and path code for it.
  - [ARCHITECTURE.md](../../ARCHITECTURE.md) names the one home; the findings register's F-84 says how it is handled;
    the game-test skill's SETUP.md no longer says staging refuses while any copy's game is open (it waits for the
    copy it changes only).
  - [KNOWN-BUGS.md](../../KNOWN-BUGS.md): KB-7 taken out.
- **Checked:** `viewer` ([test_install_recovery.py](../../tools/viewer/tests/test_install_recovery.py): made-up
  installs with a renamed copy, a same-size launcher with other bytes and the stand-in's size, over a mocked process
  table; a copy under a name of its own; paths that can't be read; the side-by-side case), `lab`
  ([test_hidden_game.py](../../tools/lab/tests/test_hidden_game.py) `GamesRunning`), `bake -k deploy -k lab_install`
  unchanged.
- **Known gaps:** another install's renamed copy is seen only under the name `XCOMLauncher.exe`. The players' Install
  script of a map pack gets the same test in the map packs' own change.
