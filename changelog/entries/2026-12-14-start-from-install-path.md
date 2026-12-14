### An agent starts from the installed folder alone: entry point, init, doctor and a draft's way back

The map maker's review plan, stage 6A: a user can tell an agent only where the editor is installed.

- **An entry point in the installed folder.** A release now has a short `AGENTS.md` at its top and a `CLAUDE.md`
  that imports it ([INSTALLED-AGENTS.md](../../tools/release/INSTALLED-AGENTS.md),
  [INSTALLED-CLAUDE.md](../../tools/release/INSTALLED-CLAUDE.md), staged by
  [make_release.py](../../tools/release/make_release.py)): what the folder is, that nothing is written in it, how to
  make or find a workspace outside it with the folder's own `mapmaker.cmd`, and that the agent then reads the
  workspace's `AGENTS.md` and skill in the same session and works from there. The sources are named apart so no
  agent working on this repository reads them as its own; the release stops on any other `AGENTS.md` or `CLAUDE.md`
  in the staged folder, and on the repository's own developer instructions at its top. The installed README
  ([GETTING-STARTED.md](../../tools/release/GETTING-STARTED.md)) gains a prompt to copy for an agent opened
  elsewhere, and how to look at a draft again.
- **`mapmaker init [<folder>]` makes or finds a workspace** ([workspace.py](../../tools/mapmaking/workspace.py)).
  Given no folder it takes the default, `XCOM map workspace` in the user's Documents, so every session started from
  the installed folder finds the same one. It refuses a folder in, or holding, the editor's installation before
  reading or writing anything (exit 2, `inside-installation`, naming the default instead), takes a folder holding
  only what an agent client leaves where it is opened (Claude Code's own settings) as empty, finishes an init cut
  short, and never adopts any other non-empty folder (exit 3, `not-empty`). Run on a workspace it brings it up to
  date as before, keeping instructions, the readme and lessons changed by hand. Its answer names the instructions,
  both skill copies and the launcher (`data`), and its next step says to read them now.
- **`mapmaker doctor` tells causes apart** ([workspace_doctor.py](../../tools/mapmaking/workspace_doctor.py), the
  doctor moved out of workspace.py): no game; this computer's own address blocked (a listener on 127.0.0.1 opened and
  reached, `loopback-blocked`); workspace files or folders this session can't read or write, each named
  (`unreadable`, `unwritable`: every file opened and a byte read, a file made and removed in each folder the map
  maker writes in); a workspace record it may not read (`record`, the other checks still made); and from the browser
  probe ([page_runner.py](../../tools/mapmaking/page_runner.py)) the driver missing (`no-driver`), the driver not
  starting (`driver-failed`, which used to end the doctor as a fault of the tool), Edge not installed (`no-edge`),
  an installed Edge not starting (`no-browser`), a page not opening (`page-failed`) and no WebGL2. Where a sandbox
  could be the cause, the next step says to check the agent's permissions before reinstalling anything; a sandbox
  named by the session's environment is noted. Nothing is changed. Commands that meet a workspace record they may
  not read now say so (`unreadable`, exit 4) instead of suggesting init. The release's own browser check stops on a
  driver that does not start too. `mapmaker doctor --help` says all of this.
- **`mapmaker open <key>` gives a draft's reopening recipe**
  ([workspace_server.py](../../tools/mapmaking/workspace_server.py) `reopening`, the command in
  [mapmaker.py](../../tools/mapmaking/mapmaker.py)): the workspace's path, the key, the project's name, id and
  saved revision, the command that starts the workspace's test server (by its whole path, so a later session can
  run it from anywhere), the address of the project on it, and when to stop it. It only reads, unless `--start`
  starts the server, which then stays until `server stop`. A command of its own rather than part of `runs`, which
  lists evidence: the recipe joins the map's record, the workspace's store and its server, and starts nothing. The
  skill's report section ([SKILL.md](../../tools/mapmaking/skill/SKILL.md)) asks for it in every draft report, and
  the workspace's [AGENTS.md](../../tools/mapmaking/templates/AGENTS.md) and
  [README.md](../../tools/mapmaking/templates/README.md) say so.
- The [guide](../../tools/release/guide/guide.html)'s "Maps made by an AI agent", the [README](../../README.md),
  [ARCHITECTURE.md](../../ARCHITECTURE.md) and the [contracts](../../research/editor-contracts.md) (the page's address
  of a project) say the same.
- **The release smoke test** ([smoke_release.py](../../tools/release/smoke_release.py)) gains an install-root step:
  the unpacked folder's entry files name the launcher; its `mapmaker.cmd`, run there with the bundled Python and no
  development Python, makes a workspace at a path with a space and a letter outside ASCII and finds it again; init
  inside the installation is refused; and no file of the installation changes. The zip check holds the entry files
  to their sources.

Checked through the command: [test_mapmaker.py](../../tools/mapmaking/tests/test_mapmaker.py) (init on a path with
spaces and letters outside ASCII, found again with hand changes kept and the editor's newer text put beside one;
init inside the installation refused; the default folder; `open` stopped, running, published and refused),
[test_workspace.py](../../tools/mapmaking/tests/test_workspace.py) (the installation and a folder holding it, a
workspace inside it, a client's settings, an init cut short), the new
[test_workspace_doctor.py](../../tools/mapmaking/tests/test_workspace_doctor.py) (each cause and its next step, the
probe's codes on a stand-in driver, a file closed to every account by its access list named by a later run of the
command, and files that init and a real test server started and stopped by separate runs wrote, all read by a later
run), a real server opened by `open --start` in [test_workspace_server.py](../../tools/mapmaking/tests/test_workspace_server.py),
and in [test_release.py](../../tools/release/tests/test_release.py) the entry point's text, the staged folder holding
no developer instructions, and the zip check. The installed texts' `mapmaker` lines are held to the parser
([test_skill_texts.py](../../tools/mapmaking/tests/test_skill_texts.py)). The mapmaking, repo and release suites
pass. A trial release (the zip, without the installer) passed 33 of the smoke test's 34 steps, the five
install-root ones and the browser and map maker steps among them: the installer, not made, was the one
missing.

Known gaps: the doctor reaches this computer's address from Python, not from Edge; a sandbox that lets one and not
the other shows as a failing page step. The default folder is not tried by the smoke test, which writes nothing
in the user's Documents.

Agent use: an agent given only the installed folder reads its `AGENTS.md` (Claude Code through `CLAUDE.md`), runs
`mapmaker.cmd init`, and is told by its answer to read the workspace's `AGENTS.md` and skill; `mapmaker doctor` and
`mapmaker open <key>` are in `--help`, the workspace's instructions and the skill. Exercised by the tests above and
by the smoke test's install-root step on a trial release.
