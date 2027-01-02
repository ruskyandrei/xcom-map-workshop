# XCOM Map Workshop

A map editor for **XCOM: Enemy Within**, made for **Long War Rebalance**. It opens one of the game's maps in your
browser, lets you change it, and builds the result into a new map, a *variant*, that the game plays like its own.
The editor builds into a separate folder and leaves the game's files alone until you choose a game action.

- **New map…** starts with one untextured ground patch spanning the grid you choose.
  Select it and choose **Material…** for a single finish or **Ground look…** then **Paint** to
  brush on textures. If you change **Map grid** later, resize the patch
  separately. You start with six soldier positions and an Abduction mission. Use **Missions…** to
  add Terror, Data recovery, Covert extraction, Crashed UFO, Landed UFO or Council bomb (LWR only).
  You can remove Abduction once another mission is selected. In **Landing zones** choose
  the default Skyranger or **Rope** intro. Install as **Additional** for
  [campaign rotation](research/experiments/EXP-174-relay-yard-campaign.md).
- **Map settings → Map identity** lets a project use its own game family. The editor generates mission names. Existing
  maps stay variants by default, even after Clear map. Check the preview for mission restrictions
  and use Additional when installing an independent map. In LWR, **Loadout description** lets
  you choose one of ten built-in Area of Operations descriptions for the squad screen.
  **Mission default** preserves each mission's original text.

- **Edit a map's pieces and lights:** move, turn, delete and copy them, and add pieces from any other map.
- **Bring your own assets.** Use **Map → Assets…** to import a static `.glb` model or make a
  material from pictures. Place a model from **Add a piece → Models** (P). Reuse a wall finish
  by saving a look. For Blender, see [Models from Blender](tools/release/BLENDER-EXPORT.md).
- **Shape the map:** prefabs you save and reuse, buildings whose floors cut away, invisible cover blocks, floors
  and ladders, landing zones, a larger grid, or a cleared map to build on.
- **Pick the missions** a map is used for and place their objects. Preview which pieces and effects the
  EXALT missions remove on that same map, and choose which ones to keep.
- **Edit Long War's patch levels for your map:** see what each one adds and what its script changes, move or delete
  its hidden cover blocks and ladders, move and size the areas it reworks, or switch a level, its script or one change
  of it off, all in your variant's own copy of the level.
- **Build** bakes the lighting for where things now stand. **Play in game** starts a battle on your variant straight
  away, with no campaign to start.

## New in 1.1.2

Adding EXALT missions to **Friends in Low Places** now keeps the blue EVAC outline
under Zhang's waypoint. The fix also protects grounded Skyranger parts on other maps.
**Rebuild affected maps and export their packs again.** Players need the updated pack.
See the [1.1.2 release notes](tools/release/notes/1.1.2.md).

## New in 1.1.1

**Export pack** records the pack name and version, the project revision used for each map and the
Workshop version that built it. Re-exporting alone adds these version details.
Use `mapmaker pack-info "<pack.zip>" --map <name>` to check a map from a mission log.
See the [1.1.1 release notes](tools/release/notes/1.1.1.md).

## New in 1.1.0

Group a lamp, hologram or sound with a prop and switch it off when the prop breaks.
In maps and prefabs, use **Align to → Ceiling** to hang a fixture and **Add → Filters & sort**
to find props that leave wreckage. **Clear EXALT** lets you start one mission layout over
while keeping its landing and evacuation area.

**Upgrading from 1.0.1?** Keep your projects, prefabs and original map files. Workshop prepares
each map again on first open. Choose **Add → All maps → Refresh** for the new wreckage filter.
Review existing **Break together** groups before rebuilding. Choose **Bake lighting** when
converting a static lamp, then replace affected installs and export fresh packs.

**Upgrading from 0.11.1?** Back up projects and prefabs before saving them in 1.1.
Version 0.11.1 cannot open the new files. Workshop prepares each map again on first use.
See the [release notes](tools/release/notes/1.1.0.md) for the changes and known limits.

## Download

Get the newest version from **[Releases](https://github.com/ruskyandrei/xcom-map-workshop/releases/latest)**:

- `XCOM-Map-Workshop-<version>-Setup.exe`: the installer (recommended). It asks for your game folder and makes Start
  menu shortcuts.
- `XCOM-Map-Workshop-<version>.zip`: the same, to unpack anywhere and start with `XCOM Map Workshop.cmd`.

Each release lists what is new and the files' SHA-256 checksums.

**Windows may warn you.** The installer isn't code-signed, so Windows SmartScreen says "Windows protected your PC".
Choose **More info**, then **Run anyway**.

## What you need

- Windows 10 or 11, 64-bit, and a browser: Edge, Chrome or Firefox.
- XCOM: Enemy Within with Long War Rebalance. Plain Enemy Within works too.
- Some free disk space: the editor keeps a copy of each map you open (about 50 to 200 MB each).

The editor is developed and tested mainly with Long War Rebalance. It is meant to work with plain Enemy Within too,
but that is less tested: reports from plain Enemy Within, or any setup other than Long War Rebalance, are welcome
(see [Reporting a problem](#reporting-a-problem)).

Everything else comes with it: its own Python and the packages it needs. It needs no internet connection and no
Unreal tools, and it contains nothing from the game: it reads your own install.

## The guide

The **user guide** explains every control on marked pictures, walks through typical tasks, and says what the editor
can't do yet.

- **[Read it online](https://ruskyandrei.github.io/xcom-map-workshop/)**: the guide as it is in this repository,
  which can be ahead of the last release.
- Every release carries its own as **User Guide.html**: Setup offers to open it, and it is in the Start menu and in
  the editor's **?** menu.
- Its source is [tools/release/guide/guide.html](tools/release/guide/guide.html).
- [GETTING-STARTED.md](tools/release/GETTING-STARTED.md) covers setting up, building, playing and the known limits.
  A release carries it as its `README.md`.
- [Play different versions of Enemy Within with separate saves](tools/lab/SEPARATE-SAVES.md) is a three-step
  guide with a ready-to-use launcher. The [full guide](tools/lab/MULTIPLE-COPIES.md) also covers running
  two copies at once and switching the version Steam starts.

## Maps made by an AI agent

The editor comes with a map maker for AI coding agents (Codex, Claude Code): run `mapmaker.cmd init "<a new folder>"`
in the editor's folder, open your agent in that folder and describe a place and a mission in a few lines. The agent
works in that folder alone, on a test server of its own, shows pictures and a report, and saves a project into your
editor only when you tell it to; later changes start from what you saved and keep your edits. It never starts the
game. An agent told only where the editor is installed reads the `AGENTS.md` there (a release's own, never this
repository's), which has it make or find the workspace outside the editor's folder and read the workspace's
instructions. The getting-started page and the guide say more; from a clone the command is
`python tools/mapmaking/mapmaker.py`, and the skill the agent follows is
[tools/mapmaking/skill](tools/mapmaking/skill/SKILL.md).

## Reporting a problem

Open an issue on the **[Issues](https://github.com/ruskyandrei/xcom-map-workshop/issues)** tab. Say which version you
have (it is in the editor's **?** menu). **Save a bug report…** in the **?** menu (or in the build window, after a
build) makes one zip of the editor's log (what was done, what went wrong and how long things took), its setup, and the
open project with its last build. Workshop masks local folder paths in diagnostics. It keeps your text
and any original model files you include unchanged. Review the ZIP before sharing it.
Workshop sends nothing automatically.

## This repository

It holds the editor's source, the tools around it and the research behind it. The source is here from the version
after 0.5.2; the tags up to v0.5.2 mark releases made before it was public.

[ARCHITECTURE.md](ARCHITECTURE.md) says how the code's parts fit, where new code goes and the rules that keep its
shape. [UI-GUIDELINES.md](UI-GUIDELINES.md) says how the editor should look and be used: editing in the 3D view, one
way to do a thing, short panels, and mock designs before a larger change.

Every change, fix and feature must also work for agents using the installed editor. Follow the
[agent support requirements](ARCHITECTURE.md#support-for-agents-in-the-installed-editor) and
[checklist](ARCHITECTURE.md#6-a-checklist-for-a-change). Include discovery through the shipped help and skill,
and test what an agent can do through that interface in the same change.

| Folder | What it holds |
| --- | --- |
| `tools/viewer/` | The editor: the server, the exporter that reads the game's maps, the three.js page (`web/`), projects, prefabs and settings ([README](tools/viewer/README.md)). |
| `tools/editor/` | The compiler and the Build: a project into a variant package, the edit made in the map itself. |
| `tools/bake/` | Our lighting baker and the code that copies, moves and removes pieces inside a map. |
| `tools/upk/` | Readers and writers for the game's packages. |
| `tools/mapmaking/` | The `mapmaker` command, [map-making](tools/mapmaking/skill/SKILL.md), the optional [map-review](tools/mapmaking/map-review/SKILL.md) for a finished or existing map, the workspace's starter texts and worked examples. |
| `tools/shapes/` | The tools for shapes made from numbers (hulls, curved walls, high ground): the game's kit pieces read as shapes, made parts, and the shape checks. |
| `tools/release/` | What makes a release: the installer and zip, the guide, the release notes. |
| `tools/lab/`, `tools/patch/`, `tools/re/`, `tools/udk/`, `unrealscript/` | The tools of the experiments: driving the game in a lab copy, patch maps made with the UDK, reading the game's executable. The editor's Build does not need them. |
| `tools/repo/` | Checks that keep the repository free of anything personal or private, the structure test that holds the code's import rules and lists its sizes ([ARCHITECTURE.md](ARCHITECTURE.md)), and `moved_code.py`, which checks that a move of code changed nothing. |
| `research/` | What was found out about the game and how: the [findings register](research/findings-register.md), the experiments (`experiments/EXP-*.md`), the [native code notes](research/native-code-notes.md) and the first [research summary](research/mission-editor-research.md). |
| [KNOWN-BUGS.md](KNOWN-BUGS.md) | The bugs known and not fixed yet: what you see, how to work round it, and the finding behind each. |
| [CHANGELOG.md](CHANGELOG.md) | The change ledger's index: one month file per month in `changelog/`, newest first, and one file per change since the last release in `changelog/entries/`, each with how it was checked. |

No game files, or anything made from them, are in the repository. Neither are the source files of other modding
projects that the research read: [source-manifest.json](research/evidence/upstream/source-manifest.json) names where
each one is.

## Working from a clone

1. Python 3.12, then `pip install -r tools/viewer/requirements.txt` for numpy, SciPy, Pillow, embreex and Playwright.
   Playwright drives a local WebGL2 browser for the map maker and release checks. Run `mapmaker doctor` in a
   workspace to see the selected browser. The guide's picture tools use Edge.
   `tools/requirements-dev.txt` names the same file. The node tests need Node.js.
2. `python tools/viewer/setup_vendor.py` fetches the page's three.js, pinned and checked.
3. `python tools/viewer/viewer.py settings` shows the settings, which hold every folder the editor uses; set **game**
   to your Steam `common` folder or the game's own folder. `python tools/viewer/viewer.py doctor` checks them.
4. `xcom_editor.cmd` starts the editor on port 8768. A map is exported from your install the first time it is opened.

`python -B tools/run_tests.py` runs the test suites and prints each failure with its traceback; name suites to run
only those (`run_tests.py viewer editor`). The bake suite takes about seven minutes (every suite together about eleven), and the suites that read the
game's maps need an install.

The tests take the install, the cache and the other folders from the settings; a test that lacks one skips and says
why. Environment variables point them elsewhere. `python -B tools/run_tests.py --help` lists every one the tests and
the tools read, what it does and what skips without it; these are the ones for running the tests on another setup:

| Variable | What it does | Without it |
| --- | --- | --- |
| `XCOM_MAP_WORKSHOP_SETTINGS` | Another settings file: every folder at once. | The settings file in Documents. |
| `XCOM_COOKED` | Another CookedPCConsole folder, for the tests that read the install's packages through `tools/lab/labpaths.py` (most of the bake and upk suites, and the viewer suite's tests of a map), and the default of each `XCOM_<MAP>_UPK`. | The configured install's; those tests skip without one. |
| `XCOM_GAME` | Another game folder, for the checks of every map the editor lists and the patch tool's config test. | The configured install; those tests skip without one. |
| `XCOM_MAP_BROWSER` | Select Edge, Chrome, Brave, Chromium, Vivaldi, Opera, Playwright Firefox or WebKit by name, or give the full path of a Chromium browser executable. Use `firefox` or `webkit` for those Playwright builds. | Try standard Windows installations in that order, then compatible local Playwright engines. The first page with WebGL2 wins. |
| `XCOM_VIEWER_CACHE` | Another viewer cache, for the compiler tests on the export of URB_Bar they pin. | The cache setting's folder; those tests skip without the export. |
| `XCOM_<MAP>_UPK` (22 of them, `--help` names each with its file) | One package of the install at a path of its own. | The file in the folder `XCOM_COOKED` names, or the configured install's; the tests that read it skip without the file. |
| `XCOM_INSTALL_TESTS` | The checks over every map of the install: `run_tests.py` sets it with `--install`, and when every suite runs. | Those checks skip. |
| `XCOM_PRE_RELEASE_TESTS` | The map maker's whole runs on a real map (minutes apiece): `run_tests.py` sets it with `--pre-release`, which the release's test run gives. | Those tests skip. |
| `XCOM_TRANSPLANT_RING` | Set to 1: the transplant oracle over every base map. | That test skips. |

The rest belong to the tools' own runs, which set them: the Build's decoded maps, a prefab test's folder, and the
lab's hidden game runs (where `XCOM_HIDDEN_SOUND=1` leaves the game's sound on).

Each suite's tests share records and helpers through a fixtures module of the suite's own, and what several suites
share is in `tools/tests/`; no test file imports another, so any one runs alone
(`python -B -m unittest discover -s tools/<suite>/tests -p <file>`).

`python tools/release/make_release.py` builds a release; the installer needs Inno Setup 6 or 7.

## Licence

The editor is under the MIT licence ([LICENSE](LICENSE)). It bundles Python, numpy, SciPy, Pillow, embreex,
Playwright (with its Node.js driver, greenlet, pyee and typing_extensions) and three.js, each under its own licence (`THIRD-PARTY-NOTICES.txt` in each release).

XCOM Map Workshop is a fan-made tool, not affiliated with or endorsed by Firaxis Games or 2K. XCOM is their trademark.
