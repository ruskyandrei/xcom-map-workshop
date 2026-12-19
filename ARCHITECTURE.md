# How the code is shaped

This is for anyone who changes the editor's code, person or agent. The [README](README.md) says what the editor does
and how the repository is laid out. This document says how the parts fit (section 1), where new code goes (section 2)
and the rules that keep the shape (section 3). A test holds what a test can hold (section 4); the rest needs
judgement, and is written here once. Section 5 says how to change the structure without changing what the code does,
and section 6 is a checklist for a change.

It describes the code as it is. A change that sets a new pattern (a new kind of module, a new home for some state)
writes the pattern here in the same commit: its section, and its row in section 2.

## 1. How the parts fit

A map goes through the editor in this order: the install's map is exported (the scene), the page edits it into a
project, the compiler turns the project into an edit, the Build makes that edit in a copy of the map and relights it,
and the packaged map is installed in the game.

**The map's export (the scene).** [`tools/viewer/export.py`](tools/viewer/export.py) (`Exporter`, run by
`viewer.py export`, and by [`exports.py`](tools/viewer/exports.py) the first time a map is opened) reads one of the
install's maps. It uses the package readers in [`tools/viewer/package.py`](tools/viewer/package.py) and
[`tools/upk`](tools/upk). It writes a generation folder in the cache (`<cache>/<Map>/<generation>/`). That folder holds
`scene.json`, with the pieces, lights, effects, sounds, decals, spawn points, buildings, missions and the tile grid,
and the meshes, materials and textures the page draws. [`scene_metadata.py`](tools/viewer/scene_metadata.py) works out the
records that need more than reading, such as what an effect is carried by or who uses a spawn point, and
[`background_sound.py`](tools/viewer/background_sound.py) the map's background sound from its script, with the beds
the editor offers (`background_sounds.json`). The contract is
`EXPORT_VERSION` in `export.py`, raised for every change of what an export holds, each raise listed beside it. An
export older than the editor's version is made again. The server picks its exports when it starts.

**The page.** [`tools/viewer/web`](tools/viewer/web): `index.html` loads [`app.js`](tools/viewer/web/app.js), the entry
module. three.js comes from `vendor/` through the import map (fetched by `setup_vendor.py`, not tracked). The page
draws the scene, edits it and keeps the project document. Each area of the page (a view, a panel, a tool, a dialog)
is a module of its own, listed in section 2. An area is mostly two modules: a pure one of its rules, records and words,
with a node test (`floors.js`, `walls.js`, `light_rules.js`), and a wiring one, made by a factory `create<Area>`, that
draws, fills its panel and changes the scene (`buildings_wiring.js`, `made_handles.js`, `lights_wiring.js`). What the
areas share has a few homes:
- [`editor_state.js`](tools/viewer/web/editor_state.js) owns the state several areas use, each value with its setter
  (section 3, "The page");
- [`edit_hub.js`](tools/viewer/web/edit_hub.js) keeps every area's panels up after an edit, an undo or a selection:
  each area registers its refresh in a named run, and whoever starts the run calls the hub;
- [`document_session.js`](tools/viewer/web/document_session.js) owns the open document's life: a project opened,
  saved and left, its unsaved state kept on the server as a draft against a lost tab and offered back, whether it has
  changes not saved (`dirty`, `saveState`, `unsavedDocument`), the banner under the header, and whether projects can
  be had on the scene open (`projectsAvailable`: not in the prefab builder, not on a patch preview);
- [`document_state.js`](tools/viewer/web/document_state.js) turns the scene into a document's state and back:
  `editStateNow` reads the edits on screen as a project records them (`editState` keeps its answer for one edit
  event), and `applyState` puts such a state back on the map, after taking the scene back to the map as exported
  (`clearEdits`) and noting what it could not put back (`projectNote`); `changes` counts what has changed. A project's
  file, its drafts and the prefab builder's document all go through these two;
- [`piece_records.js`](tools/viewer/web/piece_records.js) writes and reads an added thing's record (a copy of a piece,
  a made piece, a cover block, a light, an effect, a sound or a lens flare) for every writer and reader, and says what
  a piece as the page holds it stands for (`isStream`, `fromOf`, `sourceKey`);
- [`project.js`](tools/viewer/web/project.js) holds the project document's shape on the page;
- [`durability.js`](tools/viewer/web/durability.js) uses the Flags panel's explicitly selected actors for
  per-piece durability. Its defaults and [`piece_durability.py`](tools/viewer/piece_durability.py) share
  [cases](tools/editor/tests/durability_cases.json). The compiler, writer and map maker use the Python rules.
- [`api.js`](tools/viewer/web/api.js) asks the server, and [`storage.js`](tools/viewer/web/storage.js) keeps what a
  browser remembers.

app.js holds only what joins the modules:
- the imports; the renderer, the camera and its controls, the world's layers and the gizmo;
- each area's factory made, in the order section 3 gives, handed the others' functions; the dialogs made with their
  elements (the first run's setup, the file dialog, the project manager, Game maps, Cache everything), the build
  queue's controller with its calls to the server (`queueCall`), and the Add panel's browsers (This map, All maps,
  Prefabs, the look picker);
- `open`, which starts the page (the map list read, the first run's install asked for, the map browser made, the map
  the address asks for opened, or the browser shown on it to prepare it) and calls `startScene`, which starts each
  area's part of the scene in its order (section 3);
- the event wiring: the panels' field handlers, the grid's pointer handlers and the draw loop, each calling what the
  factories return;
- a few helpers that join the page's own objects to the modules: `$`, the sun's shadows asked for again
  (`touchShadows`), the edit event's memo around the hub's edit run (`editChanged`, the gizmo's `onEdit`), the hub's
  `scene` run with the state a scene change sets (`sceneChanged`), the made pieces' looks read as the page loads (`readLooks`) and a toggle button's handler
  (`toggleButton`);
- and only the state its own wiring reads (section 3, "The page").

`window.viewer`, the hooks the browser checks drive, is made by [`test_api.js`](tools/viewer/web/test_api.js)
(`createTestApi`) and set by `startScene` once the scene has opened.

**The server.** `viewer.py serve` ([`tools/viewer/viewer.py`](tools/viewer/viewer.py)) serves the cache's exports, the
page and the editor's JSON routes. After special GET and HEAD replies, `Handler.ROUTES` lists each verb's areas in order. The first
handler to answer wins. Each `handle_<area>` hands its routes to the corresponding module, including
[`projects.py`](tools/viewer/projects.py), [`play.py`](tools/viewer/play.py), [`manager.py`](tools/viewer/manager.py),
[`buildqueue.py`](tools/viewer/buildqueue.py), [`library.py`](tools/viewer/library.py),
[`prefabs.py`](tools/viewer/prefabs.py). Every folder comes from
[`settings.py`](tools/viewer/settings.py) (`Documents\XCOM Map Workshop\settings.json`) or an argument. The server
keeps the editor log ([`editor_log.py`](tools/viewer/editor_log.py)): its requests, its jobs, its failures, what it
prints and the page's own events, one file per start beside the settings file, which Save a bug report
([`bug_report.py`](tools/viewer/bug_report.py)) zips with the project and its last build when the user asks.

**A project.** [`tools/viewer/projects.py`](tools/viewer/projects.py) keeps one JSON document per project in the
projects folder or a subfolder. It is saved atomically with the revision it was based on, so a save from an older revision is refused
as a conflict. The document says `schema: xcom-map-workshop/project` and its `schemaVersion` (`SCHEMA_VERSION`, with
the versions still read in `READ_VERSIONS`). Its `source` names the map and the SHA-256 of the map's package, by
which the Build finds the export and checks the install's map. It holds the edits: the map's pieces changed or
deleted (`overrides`), added pieces, groups, buildings, lights, effects, sounds, spawn points, landing zones, missions
and the map picture. Optional `mapIdentity` sets the family and mission labels written by Build. Only New map
projects hold a `blankBase` recipe for their locally prepared source. [`research/editor-contracts.md`](research/editor-contracts.md) is the contract. The page
writes the document; the compiler reads it.

**The compiler.** [`tools/editor/compiler.py`](tools/editor/compiler.py): `compile_project(doc, scene, ...)` gives
`(spec, report)`. The spec is the edit, the same bytes for the same project and export. The report gives the errors
(which stop a Build), warnings, notes and the records left out. Each edit family is a class in a module of its own,
which the `Compiler` makes for itself and holds as an attribute named as its module (`self.spawn_edits`):
- [`spawn_edits.py`](tools/editor/spawn_edits.py) (`SpawnEdits`): the base map's spawn points;
- [`effect_edits.py`](tools/editor/effect_edits.py) (`EffectEdits`): the map's effects, ambient sounds and lens flares;
- [`light_edits.py`](tools/editor/light_edits.py) (`LightEdits`): the map's placed lights, and the area lights its
  glowing pieces take along; the project's time of day (`sun`): the native edit's `sun` lane, which the Build sets on
  the map's sun or moon and sky light in place, the TimeOfDay the variant's records get, and its sky (`dome_mark`: the
  chosen dome of another map copied where the map's own domes stood, those taken out);
- [`flag_edits.py`](tools/editor/flag_edits.py) (`FlagEdits`): pieces' flags (walking, cover, sight, floor, mouse);
- [`state_edits.py`](tools/editor/state_edits.py) (`StateEdits`) handles starting damage and durability on originals and copies.
- [`diagonal_edits.py`](tools/editor/diagonal_edits.py) (`DiagonalEdits`): the diagonal cover the project marks by
  hand (its marks, and the map's marks it takes away);
- [`atmosphere_edits.py`](tools/editor/atmosphere_edits.py) (`AtmosphereEdits`): the map's height fog and
  post-process members the project changes, which the Build writes on its WorldInfo
  ([`native_world.py`](tools/bake/native_world.py));
- [`made_edits.py`](tools/editor/made_edits.py) (`MadeEdits`): walls, floors, roofs and ground shapes made from
  numbers, cut into pieces where they are too large, and the blasts that break a fracturing piece; the posts at its
  made walls' joints are worked out by [`wall_posts.py`](tools/editor/wall_posts.py), pure functions it calls
  (walls.js `madeWallPosts` is their twin);
- [`building_edits.py`](tools/editor/building_edits.py) (`BuildingEdits`): buildings made from nothing, and the map's
  own buildings changed or deleted;
- [`mission_edits.py`](tools/editor/mission_edits.py) (`MissionEdits`): the map's grid made larger or smaller, the
  clear, the drop-in rule, landing zones, missions and the places units are dropped at;
- [`group_edits.py`](tools/editor/group_edits.py) (`GroupEdits`): the user's groups that break together, and what
  of each group breaks with it;
- [`floor_edits.py`](tools/editor/floor_edits.py) (`FloorEdits`): the floor a project leaves and the floors its
  pieces are checked against: the cursor's floors, the floor flat pieces give, ladders' climbs, the building floor a
  copy stands in, and the map's floor tiles still there;
- [`ladder_edits.py`](tools/editor/ladder_edits.py) (`LadderEdits`): the invisible ladders a project adds, their
  climbs worked out with the ladder copies' by the floors family;
- [`patch_edits.py`](tools/editor/patch_edits.py) (`PatchEdits`): Long War's patch levels as the project switches them
  and the parts and rework areas it moves, sizes or deletes in a level's copy, with the rules that join them (a change
  that goes with what is deleted, a kept piece no area reworks any more, a level off, the clear wins, the helpers that
  go by themselves; the patch levels plan, section 4), and its script off or the changes of it cut, two in a row
  folded into one edit (`fold`). The compiler hands it the overrides of a level of kind `lwr` (`owns`, `override`)
  and asks it which hidden helpers the project owns or a level off takes (`owned_by_project`, `off`); its lanes are
  the patch levels' rows of `streamMoves` and `streamHides`, and `streamAreas`, `streamScripts` and `dropStreams`
  (`spec`).

The `Compiler` class holds only what joins them: the document's and the export's checks; `run`, which calls the
passes in their order; the family gates (`FAMILIES` says which families build for every project); the map's own
pieces moved, deleted and copied and the pieces of other maps (`overrides` and `added`, with the assemblies and the
grid rule); cover blocks (`cover_add`); `spec`, which puts the families' lanes together; the diagnostics (`error`,
`warn`, `note`, `leave_out`) through which the families report; and one-line forwarders to a family's method that a
test or a tool calls on the compiler by name (`stage`, `cursor_storeys`). The helpers its passes share (the grid
rule's poses, the assemblies, a cover block's shape) are functions of the module beside it, and `find_export` and
`main` run it from the command line.

The tables and helpers that the compiler and its families share (`FAMILIES`, `short`, `tidy` and the others its
`__all__` names) are in [`compiler_tables.py`](tools/editor/compiler_tables.py). The compiler takes them all with
`from compiler_tables import *`, so `compiler.FAMILIES` is that module's object. A piece of another map comes from the
library of other maps' pieces as [`piece_lookup.py`](tools/editor/piece_lookup.py) (`Library`) asks it, and
`native_split(spec)` in [`native_edit.py`](tools/editor/native_edit.py) splits the spec into what a patch would do
(nothing, for every project the compiler accepts today) and the native edit. The compiler names both again
(`compiler.Library`, `compiler.native_split`), and what uses them uses them there.

**The native edit.** It is the dict `native_split` ([`native_edit.py`](tools/editor/native_edit.py)) returns, the
contract between the compiler and the Build. It is a set of lanes: `copies`, `breakOriginals`, `hides`, `assemblies`,
`covers`, `buildings`, `buildingEdits`, `lights`, `effects`, `sounds`, `flares`, `spawns` and the others
`native_split`'s docstring lists. The Build writes it as `native-edit.json` in its work folder and hands it to the copy
tool.

**The Build.** [`tools/editor/build.py`](tools/editor/build.py) (`Build.run`) takes a saved project to a finished
package and never touches a game install: the install is only read. Its stages, in order:
- snapshot: the saved project, and the map's export and the pristine base map from the install, both found by the
  map's SHA-256;
- compile, and a preflight that every name the build writes is free for this project;
- patch, only when the native edit leaves a patch something to do;
- shell, which equips the game's blank map with what a battle needs;
- pieces of other maps, staged in a copy of the base map;
- light: the copy tool, then the seeds, the map picture and the lightmaps put inside the map;
- package.

A Build is given what it builds as one record, `BuildInputs`: the project, its folders, the options a command line
gives and the stand-ins a test gives for its tools. `main` makes it from the command line, which is how the server's
builds start it (as a process). `Build.__init__` reads the record once, and names the state each stage fills, with
the stage. The install's files (its maps under `XEW/XComGame/CookedPCConsole`, its config under `XEW/XComGame/Config`)
are found by `lwr_file` in [`game_files.py`](tools/editor/game_files.py), which the prefab test's stage
([`prefab_stage.py`](tools/editor/prefab_stage.py)) uses too, so that it need not load the Build.

A quick build makes the same edit without the relight. It hands on the package folder
`<output>/<Variant>/`: `CookedPCConsole/<Variant>.upk` (with the intro and stream copies its records need),
`README.txt`, and `manifest.json`. The manifest holds the project's revision, the source map's hash, each file with
its hash, the config lines, each stage's result, and whether the build was quick. A baked Build's (one that relit the
map) also names which built actor each project piece became and the components it relit, and keeps the project as
built: from them the server exports the Build's own light into the cache
([`build_light.py`](tools/viewer/build_light.py)), by which the page's Game look lights the pieces still as built.
Its `tools` names the code that
made it, each file with its hash: build.py and the modules of `tools/editor` it imports (`editor_modules`), and the
modules of `tools/bake` and `tools/upk` that the tools it runs and build.py itself import (`tool_modules`), both found
from their imports.

**The copy tool.** [`tools/bake/native_copy.py`](tools/bake/native_copy.py) (`build`) makes the native edit in a copy
of the pristine base map, with the growing writer ([`tools/upk/package_grow.py`](tools/upk/package_grow.py)). Each copy
is a new actor with a fresh name and net indices. Its tiles are seeded under a rebuild volume. The hidden pieces are
taken out. Each other lane has a maker module that `build` calls: [`native_lights.py`](tools/bake/native_lights.py),
[`native_effects.py`](tools/bake/native_effects.py), [`native_sounds.py`](tools/bake/native_sounds.py),
[`native_flares.py`](tools/bake/native_flares.py), [`native_spawns.py`](tools/bake/native_spawns.py),
[`native_durability.py`](tools/bake/native_durability.py) for actor-local toughness and damage columns,
[`cover_blocks.py`](tools/bake/cover_blocks.py), [`buildings.py`](tools/bake/buildings.py) and the made pieces'
modules (`frac_walls.py`, the generators `frac_wall.py`, `frac_slab.py`, `ground.py` and `made_shell.py`, the splitter `made_split.py`,
the one texture mapping every generator calls, [`uv_mapping.py`](tools/bake/uv_mapping.py), and the mesh every
generator makes from its polygons, [`made_mesh.py`](tools/bake/made_mesh.py)). A fracturing
piece's fragment columns, read, carried with its copy and edited for what the edit hides and copies, are
[`frac_columns.py`](tools/bake/frac_columns.py)'s, which the steps and the made walls call. With `--bake`, the copies
get lighting of their own and the relight runs. It writes the variant map and a fixture manifest.

A Build of the copy tool is one record, `BuildState`. Its first fields are the inputs: the map, the output folder,
the variant, the copies, the native edit's other lanes and the options. The caller makes it: `main` through
`edit_state`, from the native edit the Build writes (`native-edit.json`) and the command line, each copy through
`copy_record`, so no field of a copy is lost on the way; a test makes its own. `build(st)` holds only what joins the
steps: it opens the map's reader and the growing writer, runs the steps in their order, with the few lanes' makers
called between them, and writes the record; its docstring lists its inputs. Each step is a function of the state that
reads its fields and writes its results to fields `BuildState` names with the step that fills them:
- the light edits (`native_lights`), then `sun_in_place`: the project's time of day, the map's sun or moon and sky
  light set where they stand (`native_lights.apply_sun`);
- `clone_copies`: the copies, an assembly's together, with their tiles, flags and blasts;
- the cover blocks, then `fracturing_copies`: the fracturing copies' columns, and the pieces made from numbers;
- the break groups, the hides (the map's Kismet letting go of the deleted pieces it names: `kismet_cut.py`) and the
  effects' lanes, then `wall_columns`: the walls' columns after them;
- `edit_buildings`: the building floors, and the buildings made and edited;
- `edits_in_place`: the map's own pieces edited where they stand (lights registered, the clear, landings, flags,
  blasts, props built broken: `prop_state.py`);
- `floors_and_cursors`: the floors' effect lists, and the cursor floors of the made slabs and of the buildings whose floors are the cursor's (`made_cursors.py`);
- `write_and_verify`: the write, and what was written read back.

Then the record: the manifest (`manifest_parts`) and, with `--bake`, the relight (`relight_command`). The growing
writer's order is the map's, so the steps keep theirs. `st.gone()` is the one answer to what the edit has taken out
so far.

**The relight.** [`tools/bake/relight.py`](tools/bake/relight.py) relights each component an edit reaches as a change
on the original bake: the map's own lights through EW's lightmap codec
([`lightmap_encode.py`](tools/bake/lightmap_encode.py)), with shadows ([`shadows.py`](tools/bake/shadows.py), Embree),
the emissive surfaces' area lights and one bounce. It writes the variant's texture cache, `<Variant>_Lighting.tfc`,
in the Build's work folder. The Build then puts those lightmaps inside the map
([`inline_lighting.py`](tools/bake/inline_lighting.py)), or fails: no build ships a texture cache. Its last stage
compresses every package it wrote (`Build.compress`, `package_edit.compress_package`), the bytes and lighting texels
nothing reads set to zero first ([`unread_texels.py`](tools/bake/unread_texels.py)).
`PieceCache` keeps a project's last baked pieces for its next build, under a key of everything their images depend on,
the sun's direction among them. When the native edit's sun turned (`sun.directionChanged`), the Build hands the copy
tool and the relight `--sun-turned`: [`sun_bake.py`](tools/bake/sun_bake.py) first gives the pieces wholly in the old
sun's shadow that the new one reaches shadow maps of their own, in the copy tool's grown map, then gives the relight's
workers every shadow map of the sun to trace from nothing in place of the reached ones, and makes the sun's map of
the level and the lighting samples' marks again, written in the relight's one write.

**The packaged map and the install.** [`tools/viewer/installs.py`](tools/viewer/installs.py) puts a package into a
game install, LWR or plain Enemy Within, and takes it back out:
- it copies the package's files into `CookedPCConsole`, each checked against the manifest first;
- it adds the variant's `DefaultMaps.ini` records ([`mapsini.py`](tools/viewer/mapsini.py) reads and writes the
  lines) and its landing zones;
- it never changes a line the install had, except when the project manager puts a variant in the base map's place.

Whether a game runs, the install's own or another copy's, is asked in one place, [`procs.py`](tools/viewer/procs.py)
(`game_running`, `game_running_elsewhere`): the game is told by its exe's folder and bytes (a renamed copy of
`XComEW.exe` is the game too), never by its name alone. The install steps, Play in game, the lab's tools and the
hidden runs all ask it.

Play in game ([`play.py`](tools/viewer/play.py), [`gamelaunch.py`](tools/viewer/gamelaunch.py)) installs one build
with a record no campaign draws, under play names of its own ([`play_names.py`](tools/viewer/play_names.py)), and starts
a battle on it. The project manager ([`manager.py`](tools/viewer/manager.py))
puts builds into the campaigns' rotation, beside the base map or in its place, and zips them into map packs
([`packs.py`](tools/viewer/packs.py)).

**The map maker.** [`tools/mapmaking`](tools/mapmaking) is a client of all of the above for an AI agent that makes
maps: the `mapmaker` command ([`mapmaker.py`](tools/mapmaking/mapmaker.py): the parser, and `FAMILIES`, the modules
whose commands it offers). It never imports the page and never starts the game.
- Every command answers with a `Result` ([`command_results.py`](tools/mapmaking/command_results.py)): findings by
  level, evidence, the next step, one JSON object with `--json`, an exit code by status.
- A workspace ([`workspace.py`](tools/mapmaking/workspace.py)) is a folder of the user's with the agent's
  instructions, the skill ([`skill`](tools/mapmaking/skill), copied from here), its maps, and stores of its own named
  by a settings file of its own, made or found by `init` and never inside the editor's installation (whose own
  `AGENTS.md`, from `tools/release/INSTALLED-AGENTS.md`, points an agent given only that folder to it);
  [`workspace_doctor.py`](tools/mapmaking/workspace_doctor.py) checks what it needs, telling causes apart by what it
  tries in the session; [`workspace_server.py`](tools/mapmaking/workspace_server.py) starts and stops the
  workspace's own test server, which it tells from any other by its process, settings file and projects folder, and
  says how to open a map on it again (`open`).
- It talks to a server only through [`editor_client.py`](tools/mapmaking/editor_client.py) (this computer only), and
  has the page do what only the page can through [`page_runner.py`](tools/mapmaking/page_runner.py) (a headless browser
  on the workspace's server). [Browser selection](tools/mapmaking/browser_choice.py) checks for WebGL2
  before the first editor action. The doctor, agent and release smoke use the same choice.
  The agent runs the named steps of [`page_steps.py`](tools/mapmaking/page_steps.py).
  [`surface_drop.py`](tools/mapmaking/surface_drop.py) calls the page's Drop to surface command for a workspace
  map or prefab and carries the measured vertical move back to the saved selection.
- A map is a folder ([`map_runs.py`](tools/mapmaking/map_runs.py): its record, its cleared base, its sources, and a
  run folder for each saved state with what was compiled, built and checked from it). A generator
  ([`map_generator.py`](tools/mapmaking/map_generator.py)) is the user's script, run in a process of its own; it
  writes records through [`map_doc.py`](tools/mapmaking/map_doc.py) (a project) and
  [`prefab_doc.py`](tools/mapmaking/prefab_doc.py) (a prefab), with pieces resolved and measured by
  [`piece_sources.py`](tools/mapmaking/piece_sources.py) from the exports
  ([`game_scene.py`](tools/mapmaking/game_scene.py)).
- Whose a map is (made here by `new`, the user's once fetched, published or in transfer, or unknown when its records
  disagree) and whether its saved project is still a state the workspace's own commands left, by the file's bytes, is
  one rule, [`map_ownership.py`](tools/mapmaking/map_ownership.py): `generate`, `new --replace` and the settings
  commands ask it before they change a map, and none of them writes over the user's work or a change by hand.
- The checks read the saved project or the built package with the editor's own readers and rules (the compiler,
  `tile_links`, the shape tools), never a copy of them. What reaches the user's editor goes through
  [`project_patch.py`](tools/mapmaking/project_patch.py), read only unless told to write, and
  [`editor_reads.py`](tools/mapmaking/editor_reads.py), which only reads (the user's prefab library and imported maps,
  and what a project or prefab taken from it needs, decided in [`project_needs.py`](tools/mapmaking/project_needs.py)).
- A project of the user's is changed by a change list (`inspect`, `patch apply`, `review`:
  [`project_edits.py`](tools/mapmaking/project_edits.py)): its form in
  [`change_lists.py`](tools/mapmaking/change_lists.py), the things its targets name in
  [`project_view.py`](tools/mapmaking/project_view.py), its operations in
  [`change_ops.py`](tools/mapmaking/change_ops.py), which make new records with the generator's own `map_doc.Doc` and
  sources, so an edit and a creation keep one set of rules.

### Support for agents in the installed editor

Every change, bug fix and feature must support the same task through the installed map maker. Plan the agent's
path when designing the change. Ship it together with its discovery instructions and checks. A fresh agent
with only the installation and workspace must be able to find the operation, understand its inputs and limits,
perform the permitted steps and verify the result without source files from a checkout or private instructions.

| When changing | What the agent needs in the same change |
| --- | --- |
| A tool, control or workflow | A named operation through `mapmaker` or its documented API. Use the page's own step where the page computes the result. Let an agent inspect the outcome through data, a report or a picture. |
| A project or prefab field, asset, setting or format | A way to discover valid choices and units, read the value, set it where editable and preserve it across creation, edits to existing work, save, reopen and build wherever applicable. |
| A rule, fix, check or warning | The same corrected behaviour on the agent path. Include actionable findings and test the original failure through that path. An existing command is enough when it already covers the task. |
| A release dependency, installation step or prerequisite | Include the required files, explain setup and recovery in shipped help, and test discovery and execution with the bundled tools. |
| An action reserved to the user | Expose the permitted preparation and verification steps. Say what remains for the user and what could not be verified. Preserve the existing consent, isolation and game boundaries. |

Keep each rule in its existing home. Share validation, Snap, transforms, records and build logic. Use shared cases
when Python and the page need separate implementations. An agent should never need to guess at a private page
function or hand-edit a project file to use a feature. For purely visual changes, keep the corresponding
inspection or picture path working. For internal work with no observable change, identify the existing path that
still covers it or explain why it has no effect on agent use.

Make the operation findable from `mapmaker --help` and command help, or `mapmaker api` with signatures and
descriptions. Link the relevant [skill](tools/mapmaking/skill/SKILL.md) topic and give a working example for
a new task. Keep setup, templates, examples, [editor contracts](research/editor-contracts.md) section 23 and
release contents in sync where affected. Test what the example does, including a refusal or failure case.
Parsing the text alone cannot establish that a command selects the intended project or saves the right value.

## 2. Where new code goes

On the page, the first module named in a row is the area's wiring, with its factory; the rest are the pure modules
its rules, records and words go in, with their node tests in `tools/viewer/tests`.

| Kind of work | Where it goes |
| --- | --- |
| Canvas input | [Pointer wiring](tools/viewer/web/pointer_wiring.js) owns the press shared by picking and drag listeners. The earlier grid handler clears it through a callback. Capture order is tool handles, sun, lights, then normal picking. Navigation and tool logic stay with their owners. |
| Library sources and records | [Donor access](tools/viewer/library_donors.py) owns listings, package reuse and digests. [Record descriptions](tools/viewer/library_records.py) supply both scans and asset reads. |
| Library index | [Row rules](tools/viewer/library_index.py) own ranking, merge and removal. [Scan workers](tools/viewer/library_scan.py) read donors and persist the index and retained scans. |
| Library reads and pre-cache | [Asset reads](tools/viewer/library_assets.py) own cache generations, donor locks and exports. [Pre-cache](tools/viewer/library_precache.py) owns batch planning, workers and cancellation. [The service](tools/viewer/library.py) keeps the runner, favourites, recent items and public imports. |
| The game's materials by name (the asset library plan's material index): every material of the donor maps, its root, parents, switches, parameters, shaders, uses, repeat, tiling and support, searched and resolved by path | [The service](tools/viewer/material_index.py) owns the files under `<cache>/materials`, the scan (`scan`: one at a time, cancelled between packages, published by an atomic replace), `stale`, `resolve` (a few paths now, on a cold cache too), `search`, `texture_file` and the server's runner (`MaterialIndexRunner`, the library runner's `material_index`). [A package's record](tools/viewer/material_scan.py) is read by a worker from the package's bytes alone, on `material_facts.py`'s records and `kit.density`. [The rows](tools/viewer/material_rows.py) are pure: holders ranked, variants, support (`RUNS`, held to the support table), repeat and tiling, tags. The format is `MATERIAL_INDEX_VERSION` (`test_material_index.py` holds it to `material_fingerprints.json`); `mapmaker looks material` reads it through the server. |
| A new area of the page (a panel, a view, a tool) | A module of its own in `tools/viewer/web`, and a row here. Its rules, records and words go in a pure module with a node test; what draws and wires its panel goes in a factory that takes what it needs of other areas as one argument object (`createProjectDialog` in [`project_files.js`](tools/viewer/web/project_files.js) and `createQueueController` in [`build_queue.js`](tools/viewer/web/build_queue.js) are the model; section 3, "The page"). |
| Opening, saving or leaving a document, its drafts kept for recovery, whether it has changes not saved, whether projects can be had on the scene open, the banner under the header | [`document_session.js`](tools/viewer/web/document_session.js) (`createDocumentSession`; `projectsAvailable` a plain export). The prefab builder's own saving and opening are in [`builder_session.js`](tools/viewer/web/builder_session.js), and share its drafts' state in [`editor_state.js`](tools/viewer/web/editor_state.js). |
| A new part of what a project keeps of the scene (saved, and put back when it opens) | [`document_state.js`](tools/viewer/web/document_state.js): `editStateNow` writes it into the state, `applyState` waits for templates before clearing, restores settings and overrides, prepares additions, awaits the roots and publishes complete entities before resolving bindings and groups. [`document_session.js`](tools/viewer/web/document_session.js) carries it between the file and those two (`openProject`, `offerProjectDraft`, `saveProject`). Then as for a field of the project document. |
| The prefab builder: the prefab's document as the scene holds it, opened, kept and saved; its size line and the ground under it, Align prefab to grid, missing pieces looked for by recipe, the Problems check | [`builder_session.js`](tools/viewer/web/builder_session.js) (`createBuilderSession`). A prefab document's rules (its size and limits, its records normalized onto its own grid) go in [`prefab_document.js`](tools/viewer/web/prefab_document.js), and the server's side in [`prefabs.py`](tools/viewer/prefabs.py). |
| A prefab saved or placed: the selection as a prefab's records, the Save as prefab dialog, the save, the prefab's picture, a prefab of the Prefabs tab read and placed | [`prefab_place.js`](tools/viewer/web/prefab_place.js) (`createPrefabPlace`). The Add panel's Prefabs tab is [`prefabs.js`](tools/viewer/web/prefabs.js)'s (`createPrefabTab`, with a prefab's words and chips as plain exports); each piece's record is [`piece_records.js`](tools/viewer/web/piece_records.js)'s. |
| The prefab library as the page holds it: its list and folder, read again after each change, and the actions on a prefab (rename, duplicate, export, delete, import), with every view of it told of a change | [`prefab_library.js`](tools/viewer/web/prefab_library.js) (`createPrefabLibrary`, given the server's routes and how to hand the user a file; `prefab_library_test.mjs`), made once by app.js and kept in editor_state.js (`prefabLibrary`). A view of the library draws from it and never asks the server for the list itself. |
| The copy carried to another map or prefab: what Ctrl+C copied packed as the page leaves (document_session.js `goTo` asks for it), kept by the tab, brought on Ctrl+V and announced as the next page opens | [`clipboard.js`](tools/viewer/web/clipboard.js) (`carryCopy`, `bringCarried`, `announceCarried`), on prefab_place.js's records and clip (`prefabRecords`'s `clip`, `prefabClip`'s `plain`); the Buildings view's boxes in [`buildings_wiring.js`](tools/viewer/web/buildings_wiring.js) (`volumeCopy`, the carried boxes in `pasteVolumes`). Its format, written and read in one place with its `format` number and size limit, is [`carried_clip.js`](tools/viewer/web/carried_clip.js) (`carried_clip_test.mjs`); a prefab document's rules stay in prefab_document.js. |
| Build and Play in game: Build's panel and its window, Play's dialog, the Game menu's Installs, the header's Build and Play buttons, the test squad's line, the prefab builder's Test in game, the build queue's chip | [`build_play.js`](tools/viewer/web/build_play.js) (`createBuildPlay`). What a build status or a play's answer says, in words, goes in [`build_window.js`](tools/viewer/web/build_window.js) or [`play.js`](tools/viewer/web/play.js); Build's panel itself is [`build_options.js`](tools/viewer/web/build_options.js), the test squad's dialog [`squad.js`](tools/viewer/web/squad.js), the prefab test's window [`prefab_test.js`](tools/viewer/web/prefab_test.js) and the queue's controller [`build_queue.js`](tools/viewer/web/build_queue.js). |
| The Lights view: a light's root, its panel section, Solo, its reach, its drag handles (and the picked effect's or sound's), the area lights following their pieces, a light added from the Add panel or a recipe, the project's light records, the Map lighting mode's buttons | [`lights_wiring.js`](tools/viewer/web/lights_wiring.js) (`createLightsWiring`). What it draws (a marker, an emission shape, a handle, Solo's lights) goes in [`lights_view.js`](tools/viewer/web/lights_view.js) (three.js, nothing of the page), and a light value's rule in [`light_rules.js`](tools/viewer/web/light_rules.js), with its node and Python tests (`shared_cases_test.mjs`, `twin_constants_test.mjs`, `test_lights.py`). The Map lighting mode's drawing of the map's own lights is [`lighting.js`](tools/viewer/web/lighting.js) (`createMapLighting`, made by `startScene`), with its light grid in [`light_grid.js`](tools/viewer/web/light_grid.js); the light it draws at a place (`lightAt`, on light_rules.js' rule, `light_at_test.mjs`) is what a lit particle's material takes (effects_wiring.js). |
| The Effects view: an effect's, sound's or lens flare's root and where it stands, the view's kinds, its panel, the Wave preview, its values' controls, the likeness, a copy added, the project's records of effects and sounds | [`effects_wiring.js`](tools/viewer/web/effects_wiring.js) (`createEffectsWiring`). What it draws goes in [`effects_view.js`](tools/viewer/web/effects_view.js) (a marker, a box, a sound's spheres) or [`effects_preview.js`](tools/viewer/web/effects_preview.js) (the likeness), three.js and nothing of the page; what a record says and what of it can change in [`effects_rules.js`](tools/viewer/web/effects_rules.js), and a particle system's stepping in [`effects_sim.js`](tools/viewer/web/effects_sim.js). |
| The Spawns view and the mission objects' moves: a spawn point's or mission object's marker, the view's families, its panel and controls, a move, turn, value, copy or delete of one, its gizmo, a spawn point added from the Add panel, the project's spawn rule | [`spawns_wiring.js`](tools/viewer/web/spawns_wiring.js) (`createSpawnsWiring`). What a marker is, draws and says goes in [`spawns_view.js`](tools/viewer/web/spawns_view.js) (its shapes take three.js as an argument) and what the game does with a spawn point in [`spawn_rules.js`](tools/viewer/web/spawn_rules.js) (`spawns_view_test.mjs`, `spawn_rules_test.mjs`, `project_spawns_test.mjs`). |
| The EXALT view (the EXALT missions and stages plans): its row and key while the project serves a data recovery or covert extraction, its list in the Views list (the parts the mission needs and its reinforcement stages, a covert extraction's as waves) and the list's place modes, the panel's sections of a hold area, an array, a reinforcement point and the evac, a hold area's floor tiles | [`exalt_wiring.js`](tools/viewer/web/exalt_wiring.js) (`createExaltWiring`), on the Spawns view's layer, gizmo and panel (spawns_wiring.js, `spawnsMode` 'exalt'; spawns_view.js `exaltPart` says which markers are its). What the list holds (each part placed or short, each stage's points, the count still to place, a hold area at its default size) in [`exalt_list.js`](tools/viewer/web/exalt_list.js) (`exaltList`, pure: `exalt_list_test.mjs`). A capture point's and a radar array's models drawn in place of their markers in every view, a model's footprint and a click on one in [`exalt_models.js`](tools/viewer/web/exalt_models.js) (`createExaltModels`, made by spawns_wiring.js: `exaltModelAt` picks one in the normal view, `exaltPickedRoots` puts the tile grid round the picked ones), from the piece library and, for an array, `library.content_model` (GET /library/model.json). What a stream's object record holds (a hold area's box and values, an array's number, deleted or added) and the rules of its floor tiles, order and placing go in [`stream_records.js`](tools/viewer/web/stream_records.js), a wave set's words and a stage's (its wave, colour, turns, units) in [`missions.js`](tools/viewer/web/missions.js) (`stream_records_test.mjs`, `missions_test.mjs`). |
| Several markers picked in the Spawns and EXALT views: Shift or Ctrl+click, box select, and what each control of UI-GUIDELINES.md section 2 does with them (copy, paste, delete, Mirror, quarter turns) and their panel | [`spawn_selection.js`](tools/viewer/web/spawn_selection.js) (`createSpawnSelection`); the markers picked are editor_state.js's `spawnPicks`, and their move as one by the gizmo is spawns_wiring.js's (`movedPicks`). |
| The Landing zones view: a zone drawn, picked, moved and turned with its gizmo, its panel and controls, a zone changed, copied, deleted or added, a mission level's own landing as a zone (`levelZones`), what follows the cleared mark | [`zones_wiring.js`](tools/viewer/web/zones_wiring.js) (`createZonesWiring`). A zone's rules go in [`spawns.js`](tools/viewer/web/spawns.js), with a landing's move and what follows it (`frameMove`, `follow`, `landingUsed`, the twins of spawns.py's and stream_edits.py's) (`clear_map_test.mjs`, `twin_constants_test.mjs`). |
| The Buildings view and box select: the buildings' records (every building the floors code reads, `allBuildings`; the map's own changed or deleted, `mapEdits`; what the project saves of them, `savedBuildings`), a floor box made, stretched, moved, copied or deleted, a building's name, kind and floors, the map's own buildings edited or read, the face handles and their drags, the cursor's floors round a box, the view's panel, the Normal button's Floor boxes, box select | [`buildings_wiring.js`](tools/viewer/web/buildings_wiring.js) (`createBuildingsWiring`). A building's or a floor's rule (the floors around pieces, the cursor's floors, a building's problems, the pieces a box lists) goes in [`floors.js`](tools/viewer/web/floors.js) (`floor_rules_test.mjs`, `map_buildings_test.mjs`, `source_floor_match_test.mjs`); a building's record in [`project.js`](tools/viewer/web/project.js) (`validBuilding`, `tidyBuilding`). |
| Switching the views: the normal view, what follows a view or a Normal view's switch changing (whether lights are drawn, what stays selected), the rail's Views button and its list, the views' keys | [`views.js`](tools/viewer/web/views.js) (`createViews`; `VIEWS`, the one table of the views: a new view is a row of it, and of the list in `index.html`). A view's own switch (`setLightsShown`, `setVolumesShown`, ...) is its module's. |
| A view's gizmo (a landing zone's, a spawn point's or mission object's, a diagonal cover mark's): its handles, modes, steps, drag, cancel, busy test and Shift+drag copy; the list of every gizmo, the pieces' and a rock point's joined, and the one that is up for the rail's buttons, G, R, V and the Snap button | [`view_gizmo.js`](tools/viewer/web/view_gizmo.js) (`createViewGizmo`, `joinGizmo`, `joinBusy`; `activeGizmo`, `anyGizmoBusy`, `cancelGizmoDrag`), the list in editor_state.js (`viewGizmos`). A view gives it where the gizmo stands, its modes, its least step and its preview, commit, revert and copy; a `TransformControls` made by hand in a view is a fault (UI-GUIDELINES.md, section 2). The steps in force are snap_steps.js's (`snapInForce`). |
| What every area's drag handles share: the pick distance, a game point as a view point, screen positions of view points, a drag along a line, a box's edge near a screen point (`boxEdgeAt`) | [`handles.js`](tools/viewer/web/handles.js) (`createHandles`; `HANDLE_PICK`, `gameToView` and `BOX_EDGES` plain exports). An area's own handles (their meshes, stems and drags) are its module's. |
| The snap setting's steps (across the floor, up, a turn) and a move, size or turn taken in them: one policy for every path that steps (the gizmo, handles, placing, drawing) | [`snap_steps.js`](tools/viewer/web/snap_steps.js) (`SNAP_STEPS`, `stepped`, `steppedMove`; `snap_steps_test.mjs`), imported by each module that steps, never a table of steps of its own. |
| A made piece (a wall, floor, roof or ground shape made from numbers): whether a piece is one, its look's donor as a template, its state and changes (each one undo step), its mesh drawn anew, where made walls meet, the picked piece's handles and their drags, a rock's corners | [`made_handles.js`](tools/viewer/web/made_handles.js) (`createMadeHandles`). What is pure about a made piece's numbers and their changes (`resizedWall`, `movedOpening`, `raisedWall`, `resizedSlab`, `movedHole`, `resizedGround`, `movedPoint`, `wallJoins`, the mesh's numbers) goes in [`walls.js`](tools/viewer/web/walls.js) or [`ground.js`](tools/viewer/web/ground.js) (`walls_test.mjs`, `ground_test.mjs`, `made_shapes_test.mjs`); its request and a plain piece's look (`madeRequest`, `isPlain`, `plainLook`) in [`made_requests.js`](tools/viewer/web/made_requests.js) (`made_requests_test.mjs`); its numbers in the free form, any kind (an older request upgraded, a face dragged with the origin staying, Pivot to corner: `freeRequest`, `resizedFace`, `pivotedToCorner`), in [`made_free.js`](tools/viewer/web/made_free.js) (`made_free_test.mjs`). |
| A made piece's texture mapping: the Wall, Floor and Ground sections' Texture mapping fold (one surface's mapping, each change one undo step), the surface picked by a click or Tab while it is open, its outline and its handles in the view (a dot that slides the pattern, a ring that turns it, a white dot that sizes a repeat) and their drags | [`made_mapping_wiring.js`](tools/viewer/web/made_mapping_wiring.js) (`createMadeMapping`), whose fold the made pieces' sections fill (`texturePanel`). The mapping's rules (each kind's surfaces, a surface from a normal, its mapping read and written, a mode's defaults, the rule `uv` and its inverse, a drag's new values in the snap steps, `mappingOrigin` for a surface aligned to the world, what the look draws on a surface and what the fold says of it: `lookSurface`, `textureNotes`; a material's own tiling and the pattern's real size: `materialTiling`, `patternSize`) go in [`made_mapping.js`](tools/viewer/web/made_mapping.js) (`made_mapping_test.mjs`; `mappingOrigin` with the compiler's `made_edits.mapping_origin` in `mapping_origin_cases.json`, `materialTiling` with the export's `materials.profile` in `material_tiling_cases.json`, a ramp's slope in its own plane with `uv_mapping.along_slope` in `slope_mapping_cases.json`); the generators' rule is [`uv_mapping.py`](tools/bake/uv_mapping.py). Whether a look's surface tiles or draws a part of a larger texture is worked out from its catalogue entry's maps as the server lists it ([`looks.py`](tools/bake/looks.py) `surfaces`, `mapped_windows` for the compiler's note). |
| A made piece mirrored in its numbers (the Mirror command's part for a made wall, floor, roof or ground shape: its ends, gaps, holes, faces, blasts, a rock's points and its texture mapping mirrored, the shift that places the new numbers, or why a mirror is refused) | [`made_mirror.js`](tools/viewer/web/made_mirror.js) (`mirroredMade`, `mirroredSurface`; `made_mirror_test.mjs`, with the cases in `made_mirror_cases.json` that `test_made_mirror.py` builds with the generators). Pure; the command that asks each area for its part is the Mirror command's own module. |
| The made pieces' looks: the look a tool draws in, the look picker's samples and what choosing a look does, the eyedropper, a made piece's look changed (with the pieces the change takes), its Look row | [`made_looks_wiring.js`](tools/viewer/web/made_looks_wiring.js) (`createMadeLooksWiring`). A look's catalogue and entries go in [`looks.js`](tools/viewer/web/looks.js), the picker's panel in [`look_picker.js`](tools/viewer/web/look_picker.js) (`looks_test.mjs`, `look_picker_test.mjs`). |
| Drawing a made piece: the Build menu's tools, a wall, room (with its roof and building), floor, roof or ground shape dragged out with its ghost and made | [`made_drawing.js`](tools/viewer/web/made_drawing.js) (`createMadeDrawing`). Where a drawn piece stands and what its numbers are (`drawnWall`, `drawnRoom`, `drawnSlab`, `roomRoof`, `drawnGround`) go in [`walls.js`](tools/viewer/web/walls.js) or [`ground.js`](tools/viewer/web/ground.js). |
| A made shape on the page (shown, not shaped): its mesh record asked for by POST with its numbers, its skins' materials, its box until its mesh loads (each part's: a sweep's, plate's, turn's, loft's), its section's words (its parts, openings, a see-through skin); a see-through skin's flags are `piece_flags.js` `shellRoles`' (the twin of `piece_flags.py` `shell_roles`) | [`made_shells.js`](tools/viewer/web/made_shells.js) (pure but for `postedMeshes`, the glTF loader's wrapper app.js makes once; `madeShellShape`, `shellWords`); the server's side is [`generated.py`](tools/viewer/generated.py) `Meshes.shell`. |
| The piece panel's sections of a made piece: the Wall section and its openings, the Floor section and its holes, the Ground section, a made shape's section, the Room section of a drawn room, an opening taken out by Delete | [`made_panel.js`](tools/viewer/web/made_panel.js) (`createMadePanel`). What an opening, a hole or a room's storeys are and say (`openingPlay`, `playWords`, `withOpening`, `withHole`, `steppedStoreys`, `slopeWords`) goes in [`walls.js`](tools/viewer/web/walls.js) or [`ground.js`](tools/viewer/web/ground.js). |
| Durability on selected props, doors and fracturing pieces | [`durability.js`](tools/viewer/web/durability.js) reads the actors selected in [`flags_panel.js`](tools/viewer/web/flags_panel.js). [`piece_durability.py`](tools/viewer/piece_durability.py) supplies the Python rules. [`native_durability.py`](tools/bake/native_durability.py) writes and verifies the built actors. |
| Break and Repair: a blast set off on a made piece or on one of the map's fracturing pieces, the Break rows and tool, a broken piece drawn without its knocked-out fragments; a destructible prop stepped through its broken looks and drawn in one (a car's or van's parts in the whole's) | [`made_breaking.js`](tools/viewer/web/made_breaking.js) (`createMadeBreaking`). A blast's record goes in [`piece_records.js`](tools/viewer/web/piece_records.js) (`cloneBlasts`), a made piece's blasts in its mesh's request in [`walls.js`](tools/viewer/web/walls.js) (`blastQuery`), and the Build's side in [`made_blasts.py`](tools/bake/made_blasts.py). A prop's looks and Break's steps are [`prop_breaking.js`](tools/viewer/web/prop_breaking.js)'s (pure: `offered`, `nextState`, `assemblyState`, `memberLook`; `prop_breaking_test.mjs`), a look drawn is `drawLook` in [`scene_pieces.js`](tools/viewer/web/scene_pieces.js). |
| A cover block, invisible floor or invisible ladder: its recipe, mesh and template, the Add panel's Invisible kind, the ground under a floor (the map's collision, Fit to ground), the piece panel's cover section and ladder section, a new record put on a piece, its handles and their drags (an invisible ladder's one, at its top) | [`cover_wiring.js`](tools/viewer/web/cover_wiring.js) (`createCoverWiring`). What is pure about a cover piece (its box and mesh, the tiles it covers and what the game makes of them, a size changed by a handle, its words) goes in [`cover.js`](tools/viewer/web/cover.js) (`cover_test.mjs`, `cover_tiles_test.mjs`), and the Build's side in [`cover_blocks.py`](tools/bake/cover_blocks.py); what is pure about an invisible ladder (its record and limits, where a new one stands, its height in the Snap setting's steps, its ends and storeys, its words, its marker's lines) in [`ladder_path.js`](tools/viewer/web/ladder_path.js) (`ladder_path_test.mjs`), the compiler's side in [`ladder_edits.py`](tools/editor/ladder_edits.py) and the Build's in [`hidden_ladders.py`](tools/bake/hidden_ladders.py). |
| The piece panel's Flags group and its chip: a piece's five flags as the project has them, a row changed (one undo step), the question about a prop's pathing gate, Reset | [`flags_panel.js`](tools/viewer/web/flags_panel.js) (`createFlagsPanel`). A flag's rule (a piece's roles and their limits, what a request does, its normalized form) goes in [`piece_flags.js`](tools/viewer/web/piece_flags.js) (`piece_flags_test.mjs`, `project_flags_test.mjs`), and the compiler's side in [`flag_edits.py`](tools/editor/flag_edits.py). |
| Select all of a kind: what counts as a piece's or an effect's kind, the pieces and effects that match (inside box select's box), the button | [`select_kind.js`](tools/viewer/web/select_kind.js) (`createSelectKind`). |
| Ctrl and the wheel stepping through what is under the cursor: the Ctrl key's state, what a click could pick under the pointer in the view that is on (the views' candidate lists: `pickAll`, `lightsAt`, `effectsAt`, `spawnMarkersAt`, `spawnBoxesAt`, `boxEdgesAt`, `volumesAt`, `zonesAt`, each beside its view's picker), the list kept for the place, the thing a notch leads to selected (a piece out of its group: the gizmo's `alone` picks and `looseKeys`), the hint, the piece panel once the wheel rests | [`pick_step.js`](tools/viewer/web/pick_step.js) (`createPickStep`). The list of distinct things, where a notch leads from what is selected, whether a list is still the place's and the hint's words go in [`pick_stack.js`](tools/viewer/web/pick_stack.js) (`pick_stack_test.mjs`). |
| The user's groups: a group's chain, its pieces, a piece's member key, the groups cloned, a group's pieces on the map now, what the selection is to the groups, the group section and chip, a group made, added to or ended (one undo step) | [`groups.js`](tools/viewer/web/groups.js): the basics as plain exports, the rest in `createGroups`. A group's record (`groupKey`, `pruneGroups`) goes in [`project.js`](tools/viewer/web/project.js), and the compiler's side in [`group_edits.py`](tools/editor/group_edits.py). |
| Align, including Drop to surface, Grid, Level, Game pose and lining pieces up with a target | [`align.js`](tools/viewer/web/align.js) (`createAlign`) moves the selection through [`gizmo.js`](tools/viewer/web/gizmo.js). [`drop_mesh.js`](tools/viewer/web/drop_mesh.js) reads the current meshes and clips the supports. [`surface_drop.js`](tools/viewer/web/surface_drop.js) finds first contact between triangles. A floor piece's level (`nearestLevel`) goes in [`floors.js`](tools/viewer/web/floors.js). |
| The play area, the map's size as the project sets it, the rail's Map grid (its handles, drags and panel, a new size as one undo step), the grid's origin and tile corner | [`map_grid.js`](tools/viewer/web/map_grid.js) (`createMapGrid`; `gridOrigin` and `tileCorner` plain exports). A stage's record (its shape and limits) goes in [`project.js`](tools/viewer/web/project.js) (`validStage`, `tidyStage`, `stageMax`), the cursor's floors in [`floors.js`](tools/viewer/web/floors.js) (`cursorStoreys`), and the compiler's side in [`mission_edits.py`](tools/editor/mission_edits.py). |
| Clear map and the landings: the landing zones as the project has them, the landing zone's pieces, the ground's height, what a clear of each part takes and keeps, the Clear map window and the clear by parts; the Missions panel, which game is set, the header's Mission picker; the Map picture dialog; the ground grid | [`clear_map.js`](tools/viewer/web/clear_map.js) (`createClearMap`). A zone's rules go in [`spawns.js`](tools/viewer/web/spawns.js) (`startingZones`, `ownLandings`, `groundOf`), a mission kind's in [`missions.js`](tools/viewer/web/missions.js), the parts a clear marks and how a project's mark is read in [`clear_parts.js`](tools/viewer/web/clear_parts.js), what an effect does in a clear in [`effects_rules.js`](tools/viewer/web/effects_rules.js) (`survivesClear`), the dialogs in [`missions_panel.js`](tools/viewer/web/missions_panel.js) and [`map_picture.js`](tools/viewer/web/map_picture.js), and the compiler's side in [`mission_edits.py`](tools/editor/mission_edits.py). |
| Map settings: what the map has everywhere and at no place (its time of day, its fog and colour, its background sound, chosen, played and set louder or softer), the window and View options' opener of it | [`map_settings.js`](tools/viewer/web/map_settings.js) (`createMapSettings`), which makes the sections' factories (the time of day's and the fog and colour's rows below). Its rules go in [`background_sound_rules.js`](tools/viewer/web/background_sound_rules.js), the beds and their waves in [`background_sound.py`](tools/viewer/background_sound.py) (the server's `/background-sounds.json` and `/background-sound.ogg`), and the compiler's side in [`effect_edits.py`](tools/editor/effect_edits.py) (`background_sound_mark`). |
| The scene's pieces: picking, a texture or material made, the loads of meshes and materials (each once, shared), a piece's root built, added or taken away, its unedited matrix, an original's parts and boxes, a piece's box, an added piece made from its template, a record's template, an original's pose rule under tile snap, an actor's pose at a render matrix | [`scene_pieces.js`](tools/viewer/web/scene_pieces.js) (`createScenePieces`; the pose's helpers `actorPose` and `movedMatrix` plain exports). The meshes loaded are kept in [`editor_state.js`](tools/viewer/web/editor_state.js) (`geometryCache`); what a material record says is the export's ([`export.py`](tools/viewer/export.py)). |
| The map's families and assemblies: the families set as they arrive, an original's assembly and its link tag, a piece's assembly (its own map's or another's); what moves as one with a piece (an assembly's core always, its other parts, a prefab's pieces and a partner with Linked pieces on) | [`map_families.js`](tools/viewer/web/map_families.js) (`createMapFamilies`). The families' rules are the server's ([`families.py`](tools/viewer/families.py)); the Add panel's use of them [`pieces.js`](tools/viewer/web/pieces.js)'s (`useFamilies`). What a piece joins is [`link_rule.js`](tools/viewer/web/link_rule.js) (pure: `assemblyPlace`, `linkKeys`; `link_rule_test.mjs`), which the gizmo's `linkFinder` takes it from. |
| The Diagonal cover view: the diagonal cover marks drawn (in the view, and in the normal view with View options' Diagonal cover), a mark picked with its corner dots and its gizmo, a corner switched or turned, a mark moved, deleted or reset (each one undo step), the Add panel's Diagonal cover entry and its placing, the marks that follow their pieces, the view's panel, the view on and off | [`diagonal_wiring.js`](tools/viewer/web/diagonal_wiring.js) (`createDiagonalWiring`). A mark's rules, records and words (the marks as the view shows them, each edit, what a project saves and reads back, the last build's words) go in [`diagonal_marks.js`](tools/viewer/web/diagonal_marks.js) (`diagonal_marks_test.mjs`), and the compiler's side in [`diagonal_edits.py`](tools/editor/diagonal_edits.py). The battle's rework areas drawn dashed, and a level's label for them, go in [`rework_draw.js`](tools/viewer/web/rework_draw.js) (the Patches view draws its levels' areas with it too). |
| The Patches view (the patch levels plan, Parts C to E): its row and key while the header's mission streams a Long War patch level, its list in the Views list (each Long War level with its tick and All on and All off, its parts counted, the project's edits of it each with Reset, its script's changes in words each with its tick, the script's tick on their head, a whole script as one row, its lights in one line, the Firaxis levels at its foot), a level picked (the map dimmed and unpickable, its parts in their colours, its rework areas drawn as the project has them), a part or an area picked by a click or Ctrl and the wheel, a part moved, turned or deleted (the pieces' gizmo takes it: `partEditable`), an area moved by its view gizmo and sized by its white reach handle or Reach, a level switched off (drawn in no view), a change picked (its targets outlined, a removed one a ghost; off: nothing outlined), its panel with On and Off, a change or the script switched by its tick, the panel or Delete, and the piece panel's Long War patch section with its Show in the Patches view | [`patches_wiring.js`](tools/viewer/web/patches_wiring.js) (`createPatchesWiring`; the cutaway asks its `patchLook` and `patchFill` how each piece is drawn, pick_step.js its `patchPartsAt`, the gizmo its `partEditable`, Delete its `patchDelete`, Mirror its `patchMirror`, navigation.js its `patchKey` for the view's keys, selection.js its `patchesAside` when something else is picked); its row is a row of views.js's `VIEWS` (`editPatches`, Shift+P, shown by `patchesServed`). The view's state (`patchesOn`, `patchPicked`, `changePicked`, `areaPicked`) and the project's switches and areas (`projectPatches`, `patchAreas`) are editor_state.js's, the switches and areas read and saved by document_state.js. What a level holds, what a change takes and its words, what a hidden cover block adds over the map, which targets lie in no rework area go in [`patch_rules.js`](tools/viewer/web/patch_rules.js) (`patchLevels`, `partsOf`, `partAdds`, `actorsOf`, `targetsOf`, `changeWords`, `levelWords`, and Part D's `patchEditable`, `levelOff`, `areaAs`, `partsAs`, `needs`, `areaNeeded`, `PATCH_HINTS`, and Part E's `changeSwitch`, `switchedPatches`, `offWords` with a sentence of a change off for each words key it can say, `OFF_WORDS`, and the last pass's `keptWords` (a cut change's kept parts), `chooserAreas` and `kindsWords`; pure: `patch_rules_test.mjs`, with a sentence template for every `words` key of [`patch_actions.json`](tools/viewer/patch_actions.json), served by GET /patch-actions.json); the compiler's side in [`patch_edits.py`](tools/editor/patch_edits.py). |
| The cutaway (which pieces are drawn and how each is cut: the Floor picker, Interior, the streams shown, the clear), the tile grid round the selection, the Floor tiles overlay, the Floor picker's buttons | [`cutaway.js`](tools/viewer/web/cutaway.js) (`createCutaway`). What is pure about them (the visible bounds, a footprint, the tiles around it, Interior's planes, the overlay's tiles) goes in [`view_layout.js`](tools/viewer/web/view_layout.js), and a piece's listings in [`floor_listings.js`](tools/viewer/web/floor_listings.js). |
| The building floors a piece is listed on (the project's buildings', the map's own), the key of the pieces' edits that the cutaway, the ground grid and Level snap follow | [`floor_listings.js`](tools/viewer/web/floor_listings.js) (`createFloorListings`). The rules (`touchedFloors`, `ruleListing`, `copyFloors`, `floorAt`, `carriedListing`, `sourceFloorMatch`) go in [`floors.js`](tools/viewer/web/floors.js), and the Build's side in [`buildings.py`](tools/bake/buildings.py). |
| Floor pieces (which pieces carry the map's floor, a floor piece's support), the Floor picker's floor under a point | [`level_snap.js`](tools/viewer/web/level_snap.js) (`createLevelSnap`). The floor rules (`ownedFloors`, `classifyFloors`, `floorStamps`, `buildingWithFloor`, `storeyHeight`) go in [`floors.js`](tools/viewer/web/floors.js). |
| The selection: what is picked (a piece, light, building's box or effect, or nothing), the views stepping aside for it, the piece panel filled for it (a cover block's or invisible floor's too), the selected piece's highlight, a ladder's ends and its chip, the grid chip of a piece the recipe snap holds, what some roots are in words and a selected root's name in a list, the pieces an actor name stands for, the selection's sets (what can be copied or deleted, what Align lines up, the floor boxes selected with pieces, what a group can hold) | [`selection.js`](tools/viewer/web/selection.js) (`createSelection`, which gives back `copyable`, `copyablePieces`, `selectedBoxes` and `groupables`; `selectionWords` and `rootName` plain exports); a ladder's climb ends in [`ladders.js`](tools/viewer/web/ladders.js). The coordinator keeps the hub order and selection reason. Heading, chips, links and source fields are local renderers. An area's own part of the piece panel (its section shown or hidden for what is picked, its panel, a chip) is the area's module's, registered with one of the edit hub's select runs, never called by name from `select`. |
| The piece panel's pose fields and the edit status (what has changed and whether it is saved, Undo, Redo, Reset, Reset all) after an edit | [`piece_status.js`](tools/viewer/web/piece_status.js) (`createPieceStatus`), the edit hub's `piece-status` refresh. The count of changes is [`document_state.js`](tools/viewer/web/document_state.js)'s (`changes`). |
| The camera (framing, the keys that move and turn it, the look-drag, the wheel, the speeds), the gizmo's mode buttons, the pivot and snap, a key of the editor | [`navigation.js`](tools/viewer/web/navigation.js) (`createNavigation`). A key calls the function of the area that owns what it does, given to the factory; the help panel in `index.html` lists the keys for users. |
| Delete, Reset piece, Reset all (each one undo step), a large step under the busy mark | [`delete_reset.js`](tools/viewer/web/delete_reset.js) (`createDeleteReset`). |
| Mirror (the size tool plan): what is picked reflected across the gizmo's pivot plane, each kind in its own way, one undo step; with Shift a mirrored copy | [`mirror.js`](tools/viewer/web/mirror.js) (`createMirror`), asking each area for its part: the gizmo's selection itself (pieces, lights, effects, cover blocks, invisible ladders, floor boxes, made pieces through `applyWall`), and the per-tile things picked in their own views (spawns_wiring.js `mirrorSpawn`, zones_wiring.js `mirrorZone`, diagonal_wiring.js `mirrorPicked`); a mirrored copy through the clipboard's `snapshot` and `pasteSnapshot`. Its rules (the axis flipped, a size, the tile plane, a point, a facing, a box, a mark's diagonals) are [`mirror_rules.js`](tools/viewer/web/mirror_rules.js) (`mirror_rules_test.mjs`). A piece's size beside its matrix and the pose readers that divide it out are [`gizmo.js`](tools/viewer/web/gizmo.js)'s (`sizeMatrix`, `unsizedActor`, `sizedMatrix`, `movedMatrix`, `transform`). |
| The Size tool (the size tool plan, design A): the gizmo's Size mode (H, the rail's Size), white handles on the six faces of what is picked, a face dragged in the Snap setting's steps with the opposite face staying (Link axes: about the pivot), the panel's Size section (dimensions typed, factors, Reset size), why a thing is not sized | [`size_tool.js`](tools/viewer/web/size_tool.js) (`createSizeTool`), the drag under way editor_state.js's `sizeDrag`. Its rules (a face drag's new length, a typed length, the least size, the factors on a piece's own axes or none where they need shear, its words) are [`size_rules.js`](tools/viewer/web/size_rules.js) (`size_rules_test.mjs`). A piece's size and its matrix are gizmo.js's, as for Mirror. |
| EXALT cleanup on the shared map | [exalt_cleanup.js](tools/viewer/web/exalt_cleanup.js) decides which pieces and effects go. [exalt_cleanup_wiring.js](tools/viewer/web/exalt_cleanup_wiring.js) (`createCleanupWiring`) supplies the EXALT view's cleanup settings (`cleanupFlyout`, which exalt_wiring.js draws in the view's row), what the missions remove drawn as gone (`cleanupHidden`, which the Effects view and the cutaway ask) and the piece panel's In EXALT missions row, registered with the edit hub's `select-sections` run. [stream_edits.py](tools/editor/stream_edits.py) passes the project's choices and protected landing actors through the native edit's `retag`. [exalt_cleanup.py](tools/bake/exalt_cleanup.py) matches the placed copies and writes their tags; which tags change is [exalt_choices.py](tools/bake/exalt_choices.py)'s (`choices`, pure, so the compiler can ask it too). Both sides read [the same cases](tools/viewer/tests/exalt_cleanup_cases.json) in tests. |
| Copy, paste and placing: a clip of the selection, a paste, the preview that follows the cursor and where a click places it (in the snap setting's steps), the Add panel shown and its tab, an entry of it chosen and placed, a copy dragged off with Shift, a drawn-only copy of pieces (the preview, the Add panel's thumbnails, the look picker's samples, `previewGroup`) | [`clipboard.js`](tools/viewer/web/clipboard.js) (`createClipboard`). A copied thing's record goes in [`piece_records.js`](tools/viewer/web/piece_records.js) (`optionsOf`, `stateOfRoot`), a group's in [`project.js`](tools/viewer/web/project.js), the pose rule's snap in [`gizmo.js`](tools/viewer/web/gizmo.js) (`recipeMove`), and a floor's height under a point in [`floors.js`](tools/viewer/web/floors.js) (`levelHeight`, `floorUnder`). |
| A piece, effect, sound or lens flare of another map read as a template: its record read, its template made, the templates a project's records name, what such a piece costs and says | [`library_templates.js`](tools/viewer/web/library_templates.js) (`createLibraryTemplates`). The records read and the templates made are kept in [`editor_state.js`](tools/viewer/web/editor_state.js) (`libraryRecords`, `effectTemplates`, `foreignEffects`, `foreignTemplates`, `donorHashes`); the Add panel's All maps is [`library.js`](tools/viewer/web/library.js), and the server's side [`library.py`](tools/viewer/library.py). |
| Prepare: the dialog that exports the map again (when it opens, before a build or a play, from a build that failed for want of it), Later's banner, a build or a play waiting for it | [`prepare.js`](tools/viewer/web/prepare.js) (`createPrepare`), and the server's side in [`exports.py`](tools/viewer/exports.py). |
| A header menu (a button with `data-pop` and its menu) | `index.html`; [`popups.js`](tools/viewer/web/popups.js) (`createPopups`) opens and closes it, one at a time, and draws a menu afresh as it opens where the menu needs it. |
| A dialog's keyboard (Tab going round its controls, its own Tab order, the focus given back), whether a dialog or the look picker is open | [`modal.js`](tools/viewer/web/modal.js): every `.modal` of `index.html` gets it once (`holdModals`); a dialog's own order is `tabOrder`; the editor's keys and windows ask `modalOpen` before they act. A dialog's own keys (Escape, its shortcuts) are its module's. |
| The Project menu drawn as it opens, the recent projects, a window its items open (the file dialog, the project manager, Game maps, Cache everything) | [`project_menu.js`](tools/viewer/web/project_menu.js) (`createProjectMenu`). A window's own dialog is its module's ([`project_files.js`](tools/viewer/web/project_files.js), [`manager.js`](tools/viewer/web/manager.js), [`gamemaps.js`](tools/viewer/web/gamemaps.js), [`precache.js`](tools/viewer/web/precache.js)), made by app.js with its elements; the first run's install dialog is [`setup.js`](tools/viewer/web/setup.js). |
| Cache everything's pictures: the look picker's and the Add panel's, drawn ahead in the page with their own drawing, a few maps at a time, and what each batch loaded into the page's tables let go | [`precache_pictures.js`](tools/viewer/web/precache_pictures.js) (`createPicturePrecache`, `createTableRelease`; `precache_pictures_test.mjs`), made by app.js with the panels' paints; its window is [`precache.js`](tools/viewer/web/precache.js). |
| The menu of the map or prefab that is open (the header's second button: what is open and its items, Open's two buttons, New prefab), drawn as it opens; the Open window made as the page opens (the map browser, the prefab cards, the switch in both heads) and its opener (`showOpen`); the map list, the map browser's making and what choosing a map does | [`map_menu.js`](tools/viewer/web/map_menu.js) (`createMapMenu`; `renderMapMenu`, which popups.js's `showPop` calls). The Open window's Prefabs side, the one place the prefab library's files are managed, and the switch both sides' heads carry, are [`prefab_browser.js`](tools/viewer/web/prefab_browser.js) (`createPrefabBrowserWindow`, `openSwitch`). The browser's dialog is [`map_browser.js`](tools/viewer/web/map_browser.js) (with the Imported chip and Remove… for a map of the library of imported maps); the list and the browser are kept in [`editor_state.js`](tools/viewer/web/editor_state.js) (`mapCatalogue`, `mapBrowser`). The Maps side's Import… opens the import step, [`map_import.js`](tools/viewer/web/map_import.js) (`createMapImport`; `foundRows`, and the words of an import's answer and of Remove… (`importedWords`, `removeQuestion`, `removedWords`), pure, in `map_import_test.mjs`), which map_menu.js makes with the browser. |
| The loading overlay's words and bar, an opening document's steps on it, a JSON file read with its progress | [`loading.js`](tools/viewer/web/loading.js) (`createLoading`). |
| The hint line under the view: a held gizmo handle's line, a short notice, the resting hint | [`hints.js`](tools/viewer/web/hints.js) (`createHints`). |
| A slow step under the busy mark (put up after a third of a second, or at once with the view's clicks and keys held), a long loop giving way, many pieces built a few at a time | [`busy.js`](tools/viewer/web/busy.js) (`createBusy`). |
| An element of text, a term and its value in a list, a count with its noun, a name's last part, a copy to the clipboard told on its button, a row of buttons used like a select, a sentence's capital | [`dom_words.js`](tools/viewer/web/dom_words.js), pure (it imports nothing), with its node test (`dom_words_test.mjs`). An area's own words go in its own pure module. |
| What the page does for an area as a map or a prefab opens (its part of the scene made, its panel or menu set for the scene) | A function of the area's module, returned by its factory and called from app.js's `startScene` at its place in the order (section 3, "The page"), given what `startScene` has worked out so far as its parameters (the streamed objects, the families' answer). What is no one area's (the page's title, View options' Full or Interior and the Map menu's items, the import notes, the gizmo's Linked button) goes in [`scene_start.js`](tools/viewer/web/scene_start.js), plain exports given what they need. |
| What an area keeps up after an edit, an undo or a selection (its panel or section, a button's state, a mark in the view) | Its area's module, which registers the refresh with the edit hub, [`edit_hub.js`](tools/viewer/web/edit_hub.js), as its factory is made (`onHub(run, name, refresh)`), under a name put in the hub's `RUNS` at the place in the run where it must be called (section 3, "The page"). |
| State of the page (a module-level `let` or a collection) | The module of the one area that uses it. State several areas use: [`editor_state.js`](tools/viewer/web/editor_state.js), exported with its setter, in the group of the area that owns it. Never app.js. |
| A rule, a record or a sentence of the page | A pure module (no three.js, no document), with a node test in `tools/viewer/tests/<module>_test.mjs`. Examples: [`piece_records.js`](tools/viewer/web/piece_records.js), [`light_rules.js`](tools/viewer/web/light_rules.js), [`spawn_rules.js`](tools/viewer/web/spawn_rules.js), [`poserule.js`](tools/viewer/web/poserule.js). |
| The game's grid numbers on the page, and the name a map's own actors begin with | [`constants.js`](tools/viewer/web/constants.js) (`TILE`, `LEVEL`, `QUARTER`; `PL`). |
| A call to the server, from the page | [`api.js`](tools/viewer/web/api.js). |
| Something a browser remembers | [`storage.js`](tools/viewer/web/storage.js). |
| A field of an added thing's record (a copy of a piece, a cover block, an invisible ladder, a light, an effect, a sound, a lens flare) | [`piece_records.js`](tools/viewer/web/piece_records.js): `recordOf` writes it (for every writer: a project, a prefab, the builder's document), `optionsOf` reads it (a project opened, a prefab placed, a paste), and `PIECE_FIELDS` names it; a case in [`piece_record_cases.json`](tools/viewer/tests/piece_record_cases.json) or [`piece_records_test.mjs`](tools/viewer/tests/piece_records_test.mjs). Then as for a field of the project document, and the prefab's check of a piece in [`prefabs.py`](tools/viewer/prefabs.py). |
| What a piece as the page holds it stands for: whether it is a streamed piece, the original it is or was copied from, a map's own piece's key in a project | [`piece_records.js`](tools/viewer/web/piece_records.js) (`isStream`, `fromOf`, `sourceKey`: plain exports). A target's key itself is [`project.js`](tools/viewer/web/project.js)'s (`targetKey`). |
| A test hook (a name on `window.viewer` that a browser check, the guide's pictures or a script reads or calls) | [`test_api.js`](tools/viewer/web/test_api.js) (`createTestApi`): the shared state and a pure module's export imported there, what a factory returns given by `startScene` in its argument object. The name goes into [`viewer_api_names.json`](tools/viewer/tests/viewer_api_names.json) in the same change (`browser_smoke.py --url <test server> --write-api-names`), which the `api-names` check holds. |
| A browser check | Register in [the runner](tools/viewer/tests/browser_smoke.py) and its grouped runs. Keep each family in a neighbouring `browser_*.py` module. Import shared actions and per-run reporting state from [browser_common.py](tools/viewer/tests/browser_common.py) so running the entry point never creates a second runner. [Schedule and reporting tests](tools/viewer/tests/test_browser_runs.py) run without a browser. |
| A route of the server | A `handle_<area>` method of `viewer.py`'s handler that hands the request to its area's module (`handle_play` and [`play.py`](tools/viewer/play.py) are the model). |
| A setting (a folder, an install) | [`settings.py`](tools/viewer/settings.py). |
| What the editor asks of a map that a project can be made on (its package, the records that play it, its streams, landing zones and MiniMods lines, where its readers find the game's texture caches, whether it is imported, the map list): a map of the install, or of the library of imported maps (the `imported` setting, one folder a map with its `map.json`) | [`map_sources.py`](tools/viewer/map_sources.py) (`maps`, `package_of`, `stream_file`, `records_of`, `landing_zones_of`, `mini_mods_of`, `caches_elsewhere`, `is_imported`, `library`, `library_entry`; `test_map_sources.py`). A caller that knows no library passes `None` and gets the install's answer; the game's map comes first on a shared name. The install's own records stay [`maplist.py`](tools/viewer/maplist.py)'s (`lwr_maps`). |
| A map brought into the library of imported maps from a file elsewhere (what the import step reads beside it: a build's manifest, a map pack's or the game's config files; its name; its own texture caches moved inside it; its own copies named for it; records made for a map with none), and a library map taken out | [`map_import.py`](tools/viewer/map_import.py) (`read`, `import_map`, `remove`; `Imports`, the routes' side behind `viewer.py`'s `handle_imports`; `test_map_import.py`). A map pack's lines are read by [`pack_lines.py`](tools/upk/pack_lines.py) (`read_ini`); a Windows dialog on this computer is [`gamesetup.py`](tools/viewer/gamesetup.py)'s `windows_dialog`. |
| A folder of the game install (its packages, its config, the base game's packages) | [`settings.py`](tools/viewer/settings.py): `game_cooked`, `game_config`, `cooked_folders` (the EW packages, then the base game's), `ew_folder`; `COOKED` for the folder of the same name a Build's package and a map pack hold. No other module the release ships spells `CookedPCConsole` in its code ([`test_game_layout.py`](tools/viewer/tests/test_game_layout.py) scans them; the few spellings left in the Build's own files are counted there). |
| A map pack: its lines (a `DefaultMaps.ini` map line, a landing zone, a borrowed picture, map info) read, typed and checked, and written as the pack's `XComLWRMapPacks.ini` (LWR 3.00.00 beta 18 and later); the zip made from the builds; the saved packs; the players' Install and Uninstall scripts | The lines in [`pack_lines.py`](tools/upk/pack_lines.py) (`parse_record`, `check_lines`, `ini_text`, `read_ini`; its error `LineError`), read by the viewer, the editor's tests and the lab's pack tool ([`pack_test.py`](tools/lab/pack_test.py)). The zip and its READMEs in [`manager.py`](tools/viewer/manager.py) (`pack`, `_pack`, `pack_readme`, `folder_readme`), the saved packs in [`packs.py`](tools/viewer/packs.py), the scripts' text in [`pack_scripts.py`](tools/viewer/pack_scripts.py). |
| A record of the map's export | [`export.py`](tools/viewer/export.py) or [`scene_metadata.py`](tools/viewer/scene_metadata.py), with `EXPORT_VERSION` raised. A mission level's objects (their kinds, groups, the evac, the wave sets, a level's own landing) and the added kinds' donor levels: [`mission_metadata.py`](tools/viewer/mission_metadata.py), on scene_metadata's spawn reader. |
| A field of the project document | [`projects.py`](tools/viewer/projects.py) and [`project.js`](tools/viewer/web/project.js), with the compiler's reading of it, and the contract in [`research/editor-contracts.md`](research/editor-contracts.md). |
| Council missions available on a second layout | [council_pairs.py](tools/viewer/council_pairs.py) matches a stock map to its original Council records, distinguishes rescue starts from scripted exits and selects the flight. [export.py](tools/viewer/export.py) keeps these optional records in `councilMissions`, outside saved base indices. Build and installation check the source again. |
| The family and mission labels of an independent map | [`map_identity.py`](tools/viewer/map_identity.py) checks the policy and resolves each mission for the compiler, Build, preview and installation. [`identity_settings.js`](tools/viewer/web/identity_settings.js) owns the fold in Map settings. The agent command lives in [`identity_settings.py`](tools/mapmaking/identity_settings.py). |
| New map and recovery of its starter | [`blank_source.py`](tools/viewer/blank_source.py) builds the local package. [`starter_landing.py`](tools/bake/starter_landing.py) adds the landing prefab, sky and ambient light. [`new_map.py`](tools/viewer/new_map.py) checks the recipe, prepares the source and creates the project. [`new_map.js`](tools/viewer/web/new_map.js) owns the map browser form and [`blank_maps.py`](tools/mapmaking/blank_maps.py) the workspace command. |
| Replace dropship intros with fast-rope landings | [`skyranger_edits.py`](tools/editor/skyranger_edits.py) resolves the squad frames. [`rope_intro.py`](tools/editor/rope_intro.py) copies the cinematic and routes it to the active landing. |
| A project's place on disk | [`project_paths.py`](tools/viewer/project_paths.py) lists files and folders for the store and output names. [`project_folders.py`](tools/viewer/project_folders.py) checks directory changes and moves under the project store's lock. The page's [folder rules](tools/viewer/web/project_folder_rules.js) choose the visible rows and replacement target. [`project_folders.js`](tools/viewer/web/project_folders.js) draws the headers and folder actions shared by Open, Save and Manage projects. |
| An edit family of the compiler | A class in a module of its own in `tools/editor`, made with the `Compiler` it works for (`self.c`), with its own tables and state. It takes what it shares with the compiler from [`compiler_tables.py`](tools/editor/compiler_tables.py), never imports the compiler, and reports through the compiler's `error`, `warn` and `note`. The compiler imports it at the top and names again the tables of it that others read through the compiler. The compiler holds it as an attribute named as its module (`self.effect_edits`), and reads the family's state through it (`self.effect_edits.ops`): the state has one home. A method of the family stays on the compiler only as a one-line forwarder, and only when a test or a tool calls it there by name (`Compiler.stage`). [`spawn_edits.py`](tools/editor/spawn_edits.py) is the model; section 1 lists the others, and the family is listed under `compiler families` in `structure.json` (section 4). |
| A table or helper of the compiler that a family reads too | [`compiler_tables.py`](tools/editor/compiler_tables.py), named in its `__all__`. One only the compiler reads stays in `compiler.py`; one only a family reads goes in the family's module (the `SPAWN_*` tables in `spawn_edits.py`, the effects' in `effect_edits.py`, the `LIGHT_*` tables and `light_rule` in `light_edits.py`). |
| Build phase timing and progress | [build_timing.py](tools/bake/build_timing.py) times the native and relight processes independently. [build.py](tools/editor/build.py) retains the per-attempt records under the work folder's logs for [profile_build.py](tools/bake/profile_build.py). The existing progress lines feed [builds.py](tools/viewer/builds.py). |
| A lane of the native edit | One change across the compiler's spec, `native_split` in [`native_edit.py`](tools/editor/native_edit.py), the copy tool and the Build. In the copy tool ([`native_copy.py`](tools/bake/native_copy.py)): a maker module in `tools/bake` (as [`native_effects.py`](tools/bake/native_effects.py)); the lane's field on `BuildState` and its reading in `edit_state` (with its line in `CommandLine.LANES` of [`test_native_copy.py`](tools/bake/tests/test_native_copy.py)); and a step, a function taking the `BuildState` that reads its fields and writes its results to fields the class names, called from `build` in the place the map's writes need. One of the inputs of `build_outputs.py` (section 5) holds the lane: its `record` fails on a lane none holds. |
| A change to a variant's landing intro (the dropship's or the fast-rope's copy: its cases, flight places, flights, end) | [`intro_copy.py`](tools/bake/intro_copy.py) (`make` for a build's own copy, `pack_copy` for a map pack's), which build.py and manager.py run. Kismet nodes the tools add to the copy (the Skyranger place plan's stage 2: a chain that picks the flight by where Long War's evac volume stands, a Set Location at the intro's end, a map's own branch or end in a pack's copy) go in [`intro_chain.py`](tools/bake/intro_chain.py), and every node written is read back by [`kismet_links.py`](tools/upk/kismet_links.py) (`intro_chains`, `intro_anchors`) before the copy is kept. The Skyranger's place is [`spawns.py`](tools/viewer/spawns.py) `skyranger_place`, where a zone's flight lands `zone_flight_place`, which zones the chain tells apart `lands_by_line` and `volume_box`, each with its twin in [`spawns.js`](tools/viewer/web/spawns.js) (`skyranger_cases.json`; `volume_box` is the compiler's alone). |
| A piece lookup (what the compiler asks of the library of other maps' pieces) | [`piece_lookup.py`](tools/editor/piece_lookup.py) (`Library`), raising `LibraryError` (in [`compiler_tables.py`](tools/editor/compiler_tables.py)) with its code for what can't be had. The library's scan and its records are the viewer's [`library.py`](tools/viewer/library.py). |
| A reader of package bytes | [`tools/upk`](tools/upk): a package's summary and tables through [`upkinfo`](tools/upk/upkinfo.py) (`summary`, `tables`), tagged properties through [`props.tags`](tools/upk/props.py), compressed chunks (a map's or a bulk payload's) through [`decomp.read_chunk`](tools/upk/decomp.py), a map's objects through the viewer's [`Package`](tools/viewer/package.py) (an export's native data through `Package.native`), a mesh component's LOD records and a bulk record through [`native_fields`](tools/upk/native_fields.py)' `mesh_lods` and `bulk_record` (each value with its place in the package; [`lighting_records`](tools/upk/lighting_records.py) and [`lightmap_fields`](tools/bake/lightmap_fields.py) give their values and places in the forms their readers take, and [`frac_walls.lod0`](tools/bake/frac_walls.py) reads the map being grown through it). |
| A compiled shader of the game: the install's RefShaderCache read (its shaders by ID, its material shader maps by base material and switches, a map's shaders by vertex factory and its uniform expressions), and a shader's SM3 bytecode decoded and listed | [`shader_cache.py`](tools/upk/shader_cache.py) (`open_cache`, `Cache`) and [`sm3.py`](tools/upk/sm3.py) (`decode`, `listing`; `oracle` runs Windows' D3DCompiler_47 for the tests only). What a material's shaders draw is worked out from these in `tools/viewer` (track A of the game-likeness plan). |
| What a material's compiled shaders draw: its program (the colour, highlight, normal, glow, cut-out and opacity sliced out of the game's bytecode, inputs followed through the vertex shader), run on numbers | [`shader_slice.py`](tools/viewer/shader_slice.py) (`slice_material`, `fold`) and [`shader_eval.py`](tools/viewer/shader_eval.py) (`run`), on `tools/upk`'s shader readers; the program's form is [research/editor-contracts.md](research/editor-contracts.md) section 9. A particle's material is sliced the same way from its emitter's particle vertex factory's shaders (`slice_material(factory=, particle=True)`: the factories' streams in `STREAMS`, the screen's inputs a soft particle reads), made by `Exporter.particle_program` for [`effects_draw.py`](tools/viewer/effects_draw.py)'s draw records (`program`, `programs`). A material's static parameter set and its resource's ID and textures, by which it finds its shader map, are read by [`materials.py`](tools/viewer/materials.py) (`static_parameters`, `resource_id`, `resource_textures`). |
| A texture as the page takes it: a block-compressed one written as the game stores it (a DDS file with every live mip), handed to the GPU as it is where the GPU has the extension its format needs, else the server's PNG of it | [`texture.py`](tools/viewer/texture.py) (`export_texture`, `container` "auto"; `dds_png`), [`texture_file.js`](tools/viewer/web/texture_file.js) (pure: `readDds`, `canTake`; `texture_file_test.mjs`), [`scene_pieces.js`](tools/viewer/web/scene_pieces.js)' `texture`, and the server's `<file>.dds.png` route ([`viewer.py`](tools/viewer/viewer.py) `dds_png`). A tool that needs a picture asks `export_texture` for a PNG. |
| A material's program on its export record: its shader map found (the matching rule), its slice made with the material's values, the textures it samples exported; a placed piece's painted colours | [`material_programs.py`](tools/viewer/material_programs.py) (`program`, `shader_key`, `match`, `painted_colours`), called by `Exporter.material` and `Exporter.component` where `Exporter.programs` is set (`export_map`, the library's pieces): never in the bake's albedo resolver. The shader cache is kept decompressed in the editor's cache folder (`shader_cache.open_cache(keep=)`). |
| The map's atmosphere: its height fog, colour grade, bloom and fog-of-war colours over the classes' defaults, its post-process volumes | [`atmosphere.py`](tools/viewer/atmosphere.py) (`read`), its defaults made from the script packages into [`atmosphere_defaults.json`](tools/viewer/atmosphere_defaults.json) (`make_defaults`; `test_atmosphere.py` holds the file to the install). In code it is the atmosphere; the user sees "Fog and colour" ("looks" are the made pieces'). |
| A material drawn by its program on the page: the program as GLSL and as numbers, the material's patch, the vertex colours it reads, its uniforms that move with time | [`material_program.js`](tools/viewer/web/material_program.js) (pure: `programGlsl`, `programFor`, `runProgram`, `evaluateUniform`, `constantAt`; `material_program_test.mjs` against the case files Python's tests hold too), [`scene_pieces.js`](tools/viewer/web/scene_pieces.js)' `withProgram`, `programColours` and `programFrame`; a particle's (its own inputs: `PARTICLE_VARYINGS`) in [`effects_preview.js`](tools/viewer/web/effects_preview.js)' `programMaterial`, its dynamic parameter stepped by [`effects_sim.js`](tools/viewer/web/effects_sim.js). |
| A light's light function (a pulse, a flicker): the material the game draws on the light, its light function shader sliced, on the light's export record; the light set to its colour times the factor each frame of the Game look | [`light_functions.py`](tools/viewer/light_functions.py) (`light_function`, `add`), called by `Exporter.run` where `Exporter.programs` is set, on [`shader_slice.py`](tools/viewer/shader_slice.py)' `slice_light_function`; the factor at a time is [`material_program.js`](tools/viewer/web/material_program.js)' `lightFunctionAt` (held with Python's `shader_eval` to `light_function_cases.json`: `material_program_test.mjs`, `test_light_functions.py`), set on the lights by [`lighting.js`](tools/viewer/web/lighting.js)' `flicker`, which app.js's draw loop calls; the form in [research/editor-contracts.md](research/editor-contracts.md) section 12. |
| The map's height fog on the page: its formula, the shared uniforms every shader drawn in it reads | [`atmosphere_shader.js`](tools/viewer/web/atmosphere_shader.js) (pure: `fogUniforms`, `fogAt`, `FOG_PARS`, `fogChunk`, `fogShared`, `setFog`; `atmosphere_shader_test.mjs`), set by [`lighting.js`](tools/viewer/web/lighting.js) with the look; a shader of its own takes `FOG_PARS` and the shared uniforms ([`effects_preview.js`](tools/viewer/web/effects_preview.js)). |
| The map's fog and colour a project changes (its `atmosphere`): the map's values with the project's over them, the record tidied, another map's look taken, the Map settings window's Fog and colour section | The rules in [`atmosphere_rules.js`](tools/viewer/web/atmosphere_rules.js) (pure: `atmosphereWith`, `tidyAtmosphere`, `lookRecord`, `lookSwatch`, `spreadPicks`; `atmosphere_rules_test.mjs`); the section in [`atmosphere_settings.js`](tools/viewer/web/atmosphere_settings.js) (`createAtmosphereSettings`, made by map_settings.js); the view's atmosphere is app.js's `viewAtmosphere`, which lighting.js and the Game look's frame read. The game's maps' looks are [`atmospheres.json`](tools/viewer/atmospheres.json) (`atmosphere.py catalogue`, served at `/atmospheres.json`). The compiler's side is `atmosphere_edits.py`, the Build's `native_world.py`. |
| The map's time of day a project sets (its `sun`): the curve blended at a time, the side's arc, the map's best time and the curve made the map's own, the record a time makes with the fog and colour of the hour (members changed by hand left alone), the Map settings window's Sun, moon and sky section (the time bar, the dial, More), the view's sun and sky light following, the sun or moon's marker on its arc | The rules in [`sun_rules.js`](tools/viewer/web/sun_rules.js) (pure: `curveAt`, `sideAt`, `bestTime`, `mapCurve`, `timeSet`, `handSet`, `tidySun`, `validSun`, `timeMarks`, `sunView` and the words; `sun_rules_test.mjs`); the curve is [`sun_curve.json`](tools/viewer/sun_curve.json), each row a light of the game's own maps, which the page asks for at `/sun-curve.json` and Python reads through [`sun_curve.py`](tools/viewer/sun_curve.py) (`load`, and `problem`, the record's shape, with the page's on the shared `sun_record_cases.json`; `test_sun_curve.py` holds the rows to T-S0's survey). The section is [`sun_settings.js`](tools/viewer/web/sun_settings.js) (`createSunSettings`, made by map_settings.js); the record as the view draws it, the one place a change of it is made (a drag previewed, then one undo step) and the marker's drag are [`sun_wiring.js`](tools/viewer/web/sun_wiring.js) (`createSunWiring`, made by app.js; `stepSun` each frame lights the view again through lighting.js's `sunMoved` and asks for the sun's shadows while the record changes); the marker and its arcs are drawn by [`sun_view.js`](tools/viewer/web/sun_view.js) (three.js alone). The compiler's side is `light_edits.sun_mark` (the native edit's `sun` lane, the report's `sun` with the records' TimeOfDay, which `sun_curve.game_time` resolves for `auto` as the page's `gameTime` does, both on `sun_record_cases.json`); the Build's is `native_lights.apply_sun` (the copy tool's step `sun_in_place`, read back by `verify_sun`) and build.py's `config_lines` (the records' TimeOfDay through mapsini.py). The sky (stage T-S6, the record's `dome`): the curve's `domes` (the skies offered, in groups), the rules `skyGroups`, `skyAt` (the one the time picks), `skySet`, `skyChoice`, `skyWords`, `validDome` (Python's `sun_curve.dome_shape`) and `isOwnDome` in sun_rules.js; the section's Sky row in sun_settings.js; the dome drawn in the Game look in place of the map's own by sun_wiring.js (`stepDome`: another map's piece read through library_templates.js, the own domes marked for the cutaway); the compiler's `light_edits.dome_mark` copies the chosen dome as a piece of another map (`Compiler.add`, the library asked for it as a sky) where each own dome stood and takes those out, the copies kept apart from the compiler's own (`dome_copies`) so no check of pieces reads the backdrop, and the Build makes them as any copy of another map and any hide. |
| The Game look's frame: the map's grade and bloom in effect at a place, the passes that draw them, the helpers drawn after them ungraded | [`game_look.js`](tools/viewer/web/game_look.js) creates the chain, resets baked light on scene open, warms the shaders and draws or captures a frame. The values and the sums in [`post_grade.js`](tools/viewer/web/post_grade.js) (pure: `postSettings`, `postUniforms`, `gradePixel`, `GRADE_GLSL`; `post_grade_test.mjs`), the passes in [`post_chain.js`](tools/viewer/web/post_chain.js) (`createPostChain`, three.js and nothing of the page), called by game_look.js's `drawFrame`, which grabView and the draw loop go through; the effects' likenesses drawn in a pass of their own after the pieces, with the pieces' depth for a soft particle's edge (`soft`, handed to effects_preview.js' `setSceneDepth`). |
| The map's placed decals in the export: a decal component's stored triangles on each surface it lies on read to its end, its frame (its actor's) and size (over the class's defaults, an archetype's members among them), what the game's decal vertex shader makes of a point; each decal's record and its mesh of parts grouped by the piece each lies on | The reader in [`decal_records.py`](tools/upk/decal_records.py) (`receivers`, `vertices`, `frame`, `coordinates`, `surface_frame`; `test_decal_records.py`, on made-up packages and the install), the records in [`decals.py`](tools/viewer/decals.py) (`records`, called by `Exporter.run` for the map and its streams); the form in [research/editor-contracts.md](research/editor-contracts.md) section 13. The survey over the install is the research tool `tools/upk/audit_decals.py` (F-210 to F-212). |
| A piece's baked light in the export: its lightmap (two atlases, scales, UV rectangle and channel) and its shadow map of the sun | [`baked_light.py`](tools/viewer/baked_light.py) (`lightmap`, `sun_shadow`, `dominant_guid`), called by `Exporter.baked` where `Exporter.lightmaps` is set (export_map: the map's own pieces and its streams; never the library's pieces); the form in [research/editor-contracts.md](research/editor-contracts.md) section 11. |
| A prop's looks in its damaged and destroyed states, read from its events (its archetype's where it saves none) and from its mesh component's two mesh-swap records, for the export and the Build alike | [`prop_looks.py`](tools/viewer/prop_looks.py) (`states`, `swap_records`, `patch_archetypes`), called by the export's `Exporter.prop_states`; the Build writes a state with it ([`prop_state.py`](tools/bake/prop_state.py): `apply`, `states_in_place`, `state_box`, `check`, called by the copy tool's `clone_copies`, `edits_in_place` and `write_and_verify`). |
| The map's baked light on the page (the Game look): the atlases packed into one, each lightmapped part's own UVs and scales, the formula | The packing and the sums in [`baked_rules.js`](tools/viewer/web/baked_rules.js) (pure: `packAtlases`, `copyBlocks`, `packedUvs`, `bakedLightAt`; `baked_rules_test.mjs`); the loading and the parts' geometries in [`baked_light.js`](tools/viewer/web/baked_light.js) (`createBakedLight`, made by game_look.js as a map opens, loaded by `warmLook`); the formula in [`lighting.js`](tools/viewer/web/lighting.js)' shared patch (`USE_BAKED`, compiled only for the Game look's target; `bakedShared`, `bakedGeometry`). |
| A baked Build's own light in the cache: which components it holds (the pieces the Build made, the ones it relit), read from the built package with the export's reader and written under the Build's ID, served to the page with what the manifest says | [`build_light.py`](tools/viewer/build_light.py) (`has_light`, `components`, `read` on `Exporter.baked`, `export`, `light`; `test_build_light.py`), asked through `BuildRunner.light` ([`builds.py`](tools/viewer/builds.py)); the manifest's fields are the Build's ([`build.py`](tools/editor/build.py) `built_actors`, `relit_components`); the form in [research/editor-contracts.md](research/editor-contracts.md) section 11. A package told where its texture caches are when none is beside it is [`package.py`](tools/viewer/package.py)'s (`Package(caches=)`, `cache_file`'s `elsewhere`). |
| A baked Build's own light on the page: whether a piece is as built, its built component, a light's place as built, the View options line; the Build's light asked for and handed to the baked light, the pieces lit by it or live after each edit, the lights changed since | The rules in [`build_light_rules.js`](tools/viewer/web/build_light_rules.js) (pure: `recordsByKey`, `sameRecord`, `changedSince`, `movedAsBuilt`, `builtComponent`, `lightPlace`, `buildWords`; `build_light_rules_test.mjs`); the wiring in [`build_light.js`](tools/viewer/web/build_light.js) (`createBuildLight`: `plan`, which game_look.js's `refreshBaked` hands to `baked_light.js`' `refresh`, and `show`); the Build's atlases packed and its pieces' geometries in [`baked_light.js`](tools/viewer/web/baked_light.js) (`setBuild`, marks 5 to 7); the lights changed since in [`editor_state.js`](tools/viewer/web/editor_state.js) (`lightsSinceBuild`), which [`lights_wiring.js`](tools/viewer/web/lights_wiring.js)' records carry (`sinceBuild`) to [`lighting.js`](tools/viewer/web/lighting.js). |
| A writer of package bytes | [`package_edit.write_edited`](tools/upk/package_edit.py) for edits in place, [`package_grow.py`](tools/upk/package_grow.py) for new exports. Both write literal LZO blocks; the Build's last stage compresses them (`package_edit.compress_package`: the bytes nothing reads zeroed by `unread_spans`, every literal block through `compress_written`, the LZO1X compressor being [`lzo1x.compress`](tools/upk/lzo1x.py) beside its decoder; F-266). |
| A made piece's numbers in the free form (`free: 1`): whether numbers are free, their extents checked, a refusal with its code, a face's texture coordinates held in the mesh's half floats | [`free_form.py`](tools/bake/free_form.py) (`is_free`, `extents`, `NumbersError`, `held`), which each generator's free path calls ([`frac_slab.py`](tools/bake/frac_slab.py), [`ground.py`](tools/bake/ground.py)); a free slab's cells, fragments and collision are [`slab_cells.py`](tools/bake/slab_cells.py)'s (`FreeSlab`). Old numbers keep their own paths, byte for byte. |
| A made wall in the free form: its look's outline at its faces, bottom and top, and a band of a tall stretched wall (the Bar look written as a measured one); its numbers checked, its cells' hashed lattice, its leaning (mitred) ends | The outline in [`wall_profile.py`](tools/bake/wall_profile.py) (`as_measured`, `thickened`, `heightened`, `windowed`, `free_shape`; `test_wall_profile.py`); the rest in [`frac_wall.py`](tools/bake/frac_wall.py)'s block "the free form" (`check_free`, `free_seeds`, `lean_ends`, `solid_box`), which builds on its cells and faces. A free wall or slab cut into pieces is [`made_split.py`](tools/bake/made_split.py)'s (`free_cuts`, `free_wall_pieces`, `free_slab_pieces`). |
| A made piece's mesh from its polygons: the polygons and their charts, the lightmap rectangle they are packed into, each face's vertices and tangent frames (a normal a corner where a made shape is smooth), its triangles wound as UE3's front faces, the fragments' runs and records, the kDOP tree | [`made_mesh.py`](tools/bake/made_mesh.py) (`Faces`, `assemble`), which each generator calls with its faces and fragments' records ([`frac_wall.py`](tools/bake/frac_wall.py), [`frac_slab.py`](tools/bake/frac_slab.py), [`ground.py`](tools/bake/ground.py), [`made_shell.py`](tools/bake/made_shell.py)). A generator's own shapes (its cells, faces, collision) stay in it. |
| A made shape (the made shells plan, kind `shell`): its record checked and held to its limits (`check`, `LIMITS`, `limits_problem`; what its numbers would make, worked out before anything is made: `size`, `size_problem`, each part module's `size`), its parts put in its frame and made into polygons with a normal a corner and each skin's slot (`faces_of`, `Surface`), its collision as its mode says (`solids`), its mesh, box and name (`build`, `local_box`, `mesh_name`); a shape too large for one mesh shared out between meshes by whole cuts (`groups`, `cut_count`, `build_all`; the compiler's copies: `made_edits.split_shell`; the one check of a shape's request that the compiler and the prefab's check both ask: `made_edits.shell_problem`) | [`made_shell.py`](tools/bake/made_shell.py); each part in a module of its own, a pure function from numbers to faces and collision pieces: [`made_shell_sweep.py`](tools/bake/made_shell_sweep.py) (a profile along a path, its mitred and rounded corners, its flat and turned ends), [`made_shell_turn.py`](tools/bake/made_shell_turn.py) (a profile turned about an axis), [`made_shell_loft.py`](tools/bake/made_shell_loft.py) (a surface through sections of one point count, on a curve along them), [`made_shell_plate.py`](tools/bake/made_shell_plate.py) (an outline with holes between two heights); a profile's or outline's edges, normals, smooth runs and bands, several sections' expanded alike, a split at a place along a line and a thickness's lining (`expand`, `expand_sections`, `split_plan`, `apply_split`, `lined`, `mirrored`) in [`made_shell_profile.py`](tools/bake/made_shell_profile.py); openings in a sweep, turn or loft, their holes, reveals and collision lines (`check`, `holed`, `reveals`, `split_line`) in [`made_shell_opening.py`](tools/bake/made_shell_opening.py). The Build's part (its materials by skin, its simple-collision flags, its flags by role) is `frac_walls.py`'s and `native_copy.py`'s, as the other made kinds' is. |
| The game material a model's material is copied from, found on a game install (the asset library plan's first gate): the control instance, its parent, textures, inputs, physical material and shader map, or what is missing and what to do | [`material_control.py`](tools/bake/material_control.py) (`resolve`, `Missing` with a code; `test_material_control.py` on a made-up install and on the configured one), on `library_donors.donor_path` for the map and `material_programs.shader_key` and `match` for the shaders. What the candidate bases are and what each samples is read over an install by the research tool `tools/upk/audit_bases.py` (F-430 to F-435), on the shipped records of [`material_facts.py`](tools/upk/material_facts.py) (a material's, texture's, mesh's and placed mesh component's record, a material's parents and the shader map it draws with). |
| Where a game material named by its path comes from for the map being built (the asset library plan, 11.2): the destination's own, an always-loaded package's, the lightest holder whose copy is the index's version, or a pinned map; what is compared before two of one path count as one; bringing each holder's in one closure; a changed install | [`material_source.py`](tools/bake/material_source.py) (`lookup`, `always_loaded`, `choose`, `bring`, `changed`; `find`, the one finder of a material by its path in a package; `missing` and `bring_roots`, what `wall_faces.stage` brings a look's and a skin's materials by), on the material index's entries (`material_index.resolve`) and `transplant.closure` and `bring`. `test_material_source.py` on made-up maps. |
| Whether a game material can be offered on a kind of made piece (a made shape, a ground shape, a made wall or floor): refused, unknown or offered with its evidence and notes, from its material index entry alone | [`material_fit.py`](tools/viewer/material_fit.py) (`fitness`, `table`; its command prints the table of a cache's index), pure, on the entries [`material_rows.py`](tools/viewer/material_rows.py) makes. `test_material_fit.py`. |
| A made piece's game materials by zone (project schema 24, prefab schema 12; the asset library plan, 11.1): the record's rule (the zones each kind has, a face's entry in `sides`, the reserved zones and the reserved `{asset, revision}` form), setting and reading one zone, the paths a document names | [`made_materials.py`](tools/viewer/made_materials.py) and [`made_materials.js`](tools/viewer/web/made_materials.js) (`problem`, `named`, `left`, `set_zone`/`setZone`, `zone_of`, `document_paths`, `stripped`; the page's `zoneLine`), pure, one rule on [`made_material_cases.json`](tools/viewer/tests/made_material_cases.json). `test_made_materials.py`, `made_materials_test.mjs`. |
| Which slots of a look each zone of a made piece draws in, and what a named zone takes, shares and loses | [`made_zones.py`](tools/bake/made_zones.py) and [`made_zones.js`](tools/viewer/web/made_zones.js) (`look_zones`, `piece_slots`, `named_slots`), pure, on [`made_zone_cases.json`](tools/bake/tests/made_zone_cases.json). `test_made_zones.py`, `made_zones_test.mjs`. |
| The compiler's family for named materials: every zone judged by the fitness rule before anything is written, lowered into a copy's `materialSlots` rows and its numbers' mappings, warned where left off; the page's answer from the same lowering | [`zone_edits.py`](tools/editor/zone_edits.py) (`ZoneEdits`, `lowered`, `mapped`, `page_answer`), called from `made_edits.free_generated`. `test_compiler_zones.py`. |
| What the Build does with named materials: the capture an attempt compiles from, each row's source in the map being built, what was left off, the manifest's `namedMaterials` table and its log line | [`build_materials.py`](tools/editor/build_materials.py) (`capture`, `choose`, `brings`, `table`, `line`), called by `build.Build`; staleness in `asset_pins.material_changes`; weight in `builds.named_weight_of` and `mapmaking/weight_checks.named_part`. `test_build_materials.py`. |
| The page's drawing of named materials: asking the server's lowering for a piece, the materials' records into the page's tables, a redraw when an answer comes; the test hooks that set and read a zone | [`made_zone_wiring.js`](tools/viewer/web/made_zone_wiring.js) (`createZoneWiring`: `wantZones`, `prepareZones`, `loadZoneMaterials`, `setZoneMaterial`, `zoneMaterialOf`), its answers in `editor_state.zoneAnswers`, drawn through `made_free.freeShape` and `made_handles`. `made_zone_drawing_test.mjs`. |
| A made shape's ground role (the made shells plan, stage S6): heights over an outline on a grid (the surface part), any part made rough by a seeded pattern in layers, a skin's texture laid by each face's own direction and its corners painted by slope from the paint catalogue's recipe, collision filled up to a simplified copy of the surface (mode `land`) | [`made_shell_surface.py`](tools/bake/made_shell_surface.py) (`check`, `build`, `collision`, `Grid`, `ring_edges`, `top_pieces`), [`made_shell_rough.py`](tools/bake/made_shell_rough.py) (`check`, `pattern`, `refine`, `roughen`, `top_words`), [`made_shell_skin.py`](tools/bake/made_shell_skin.py) (`apply`, `box_uv`, `check_paint`, the paint catalogue's reader `catalogue`, `recipe`, `layer_colour`, `paint_notes`; the catalogue is [`looks/paint.json`](tools/bake/looks/paint.json)), [`made_shell_land.py`](tools/bake/made_shell_land.py) (`pieces`); `made_shell.py` registers the part, the mode and the mapping, and calls rough and the skins from `faces_of`. Pure, tested in `test_made_shell_ground.py`. |
| What made shapes' numbers come to, kept on disk between processes and builds (their meshes' boxes, faces with their meshes, collision), by their numbers and the digest of the code that makes them | [`made_store.py`](tools/bake/made_store.py): the entry's bytes and name (`encode`, `decode`, `entry_name`, `code_digest` over `SOURCES`, which `test_made_store.py` holds to `made_shell.py`'s imports) apart from the folder's reads, writes and cap (`read`, `write`, `prune`, `CAP`); the folder is the environment's `XCOM_MADE_SHAPES` (`ENV`), which the Build ([`build.py`](tools/editor/build.py) `unpacked`) and the editor's server ([`viewer.py`](tools/viewer/viewer.py) `serve_cache`) set to the cache's `.made-shapes`. `made_shell.py` (`_facts`, `_made`, `_solids`) is its one reader and writer; what it keeps in memory stays its own. |
| The user's own assets on disk (models imported from `.glb` files, materials made from pictures, saved looks): their records checked, listed, read, saved as whole revisions with the one before kept, imported, deleted and restored, an older or newer editor's records read and never rewritten on open, an asset's content digest | [`asset_store.py`](tools/viewer/asset_store.py) (`AssetStore`, `validate`, `content_digest`; research/editor-contracts.md section 24). A folder of files swapped in whole, under a journal settled before the next listing, is [`publication.py`](tools/viewer/publication.py)'s `swap_folder` and `recover_folder`, and the store's lock its `FileLock`; the conditions a tool's write names are `projects.conditions` and `projects.unmet`, shared with the project and prefab stores. A new schema keeps the old ones readable (`READ_VERSIONS`) with a fixture of each in [`asset_fixtures`](tools/viewer/tests/asset_fixtures). |
| A placed model's meshes: its asset's geometry under the placement's signed scale (positions, normals by the inverse transpose, winding where it mirrors), a lightmap chart an island, cuts by the real limits (65,535 corners, 1,022 texels a side), its collision's solids under that scale, one variant a distinct geometry | [`made_model.py`](tools/bake/made_model.py) (`placed`, `layout`, `local_box`, `solids`, `made_collision`, `build`, `variant_key`, `mesh_name`). |
| What a model's material slot becomes in the game (its colour with the vertex colours and the glow's hue, its shine, its glow mask) and what it changes or leaves out, said in notes | [`model_slots.py`](tools/bake/model_slots.py) (`glow_colour`, `shine`, `vertex_colours`, `paint_colours`, `notes`, `rows`, `glow_facts`): pure arithmetic over model_file's model; [`material_make.py`](tools/bake/material_make.py) writes its textures, the store's import, [`asset_model.py`](tools/bake/asset_model.py)'s geometry and the compiler read its notes. |
| A model's levels of detail: its drawing nodes named as levels grouped with their triangles, the level its record builds chosen, what is left out said | [`model_detail.py`](tools/bake/model_detail.py) (`level_of`, `groups`, `chosen`), applied by [`asset_model.py`](tools/bake/asset_model.py) `detail_of` to everything made of a model (its geometry, collision, slot textures and both previews). |
| A placed model's mesh written indexed: its corners' tangent frames (the file's, or derived and smooth, split where handedness flips) and each corner kept once in its section where everything the mesh stores is the same | [`model_mesh.py`](tools/bake/model_mesh.py) (`frames`, `pre_keys`, `corners`, `assemble`), called by [`made_model.py`](tools/bake/made_model.py) `layout` and `build`; the made shapes keep [`made_mesh.py`](tools/bake/made_mesh.py)'s `assemble`. |
| A placed model's light charts: the second texture coordinates where they serve, else the first set's islands joined through shared edges, else split by direction and to single faces; the packed coordinates read again after their rounding | [`model_charts.py`](tools/bake/model_charts.py) (`make`, `edge_islands`, `overlapping`, `check`, `METHODS`). |
| A `.gltf` and its files made into one self-contained `.glb`: only the files given read, every address resolved against them, links, schemes, absolute, parent, device and case-alias names refused, the files, bytes and pixels bounded first | [`model_bundle.py`](tools/bake/model_bundle.py) (`bundle`, `listing`, `files_listing`, `name_problem`, `stored_names`); the store's `import_gltf` keeps the originals under the asset's `source/`. |
| The script an artist runs inside Blender to export a model as the editor reads it best (a temporary evaluated copy, triangulated, pivots, `UCX_`/`UBX_` helpers, tangents, an optional lightmap set, a static pose; procedural materials named) | [`tools/blender/export_for_workshop.py`](tools/blender/export_for_workshop.py): it imports Blender's `bpy`, so no module of ours imports it and its tests load it without Blender; the release ships it as an extra with its guide page, [`BLENDER-EXPORT.md`](tools/release/BLENDER-EXPORT.md). |
| A model's collision by its mode: the file's `UCX_`/`UBX_` helpers checked, filled boxes from a bounded grid with its leaks and closed passages, a true convex hull a part, or none; placed under a signed scale | [`model_collision.py`](tools/bake/model_collision.py) (`make`, `placed`, `corners_of`, `filled`, `part_hulls`, `given`, `grid_problem`, `LIMITS`, `CollisionError`), made once in the asset's frame and cached with its geometry ([`asset_model.py`](tools/bake/asset_model.py) `collision`). |
| What a placed model's solids do to the tiles (filled, low or high cover each way, a floor on top, the tiles a side 32 to 56 units into its tile leaves without cover), forecast before any build | [`model_tiles.py`](tools/bake/model_tiles.py) (`forecast`, `words`, `model_flags`): the Build's own tile emulation ([`tile_build.py`](tools/bake/tile_build.py)) over flat ground and the solids; read by the compiler's `cover-gap` ([`model_edits.py`](tools/editor/model_edits.py)), `mapmaker asset show`/`check` and `check project`'s `models` part. |
| What the Build writes for its placed models: meshes once a variant, their slots' instances and textures once a content, in the made pieces' package and its `Materials` group; a model's request checked | [`model_writer.py`](tools/bake/model_writer.py) (`check`, `Models`), called by [`frac_walls.add_walls`](tools/bake/frac_walls.py). |
| A model's textures and its material instance: the control copied, its pictures as the game's textures of each role (F-433: the packed mask sRGB, the normal map's group and unpacking), mips through the threaded encoder, kept in `<cache>/materials/custom/` | [`material_make.py`](tools/bake/material_make.py) (`slot_textures`, `encoded`, `texture_data`, `instance_data`). |
| The compiler's placed models: the record checked, the asset taken from the build's capture, the donor chosen in the map being built, the copies cut, boxed and flagged, a missing asset left out with its reason | [`model_edits.py`](tools/editor/model_edits.py) (`ModelEdits`), a compiler family. |
| Which revision of each of the user's assets a build uses: captured once an attempt beside the project's snapshot, the table the manifest keeps, and the one judgement of a build against the store | [`asset_pins.py`](tools/viewer/asset_pins.py) (`capture`, `Pins`, `changes`, `stale_words`, `references`). |
| A model file read: a self-contained glTF binary checked before any array is made, its default scene walked, its triangles, normals, texture coordinates, materials and pictures, what it can't take refused with where and what to do, the import's limits | [`model_file.py`](tools/bake/model_file.py) (`read`, `file_bytes`, `verify_pictures`, `to_game`, `facts`, `LIMITS`, `ModelError`), the one reader every caller uses: the asset store's import, the Build ([`asset_model.py`](tools/bake/asset_model.py), [`made_model.py`](tools/bake/made_model.py)), `mapmaker asset` and, in a later stage, the page's mesh. Its tests make their files in code ([`shared_fixtures.Glb`](tools/tests/shared_fixtures.py)). |
| What one of the user's models comes to (its triangles at its size and pivot in the game's frame, its size in tiles and storeys, the limits it meets), kept in the cache under its content digest | [`asset_model.py`](tools/bake/asset_model.py) (`geometry`, `facts`, `limit_table`, `cached`, `prune`, `ASSET_MODEL_VERSION`, `SOURCES`, which its test holds to its imports): `<cache>/assets/<digest>/`, in [`made_store.py`](tools/bake/made_store.py)'s entry format; made again from the asset's files when missing, damaged or of other code, never the only copy. |
| A reference to an asset or a game object, an asset's size, a placement's scale | [`asset_refs.py`](tools/viewer/asset_refs.py) and its twin [`asset_refs.js`](tools/viewer/web/asset_refs.js), held to one case file, [`asset_ref_cases.json`](tools/viewer/tests/asset_ref_cases.json) (`shared_cases_test.mjs` and `test_asset_refs.py`): each answers None or a problem's code and words. |
| The piece of the map a placed model is copied from (its donor: a plain piece of the map's own level that collides, at its own size, shown, of no assembly, the lightest; the record's `from` a hint), chosen anew at each compile and where the page places one | [`model_donor.py`](tools/viewer/model_donor.py) (`choose`, `usable`, `none_words`) and its twin [`model_donor.js`](tools/viewer/web/model_donor.js) (`chooseDonor`, `usableDonor`), pure, held to [`model_donor_cases.json`](tools/viewer/tests/model_donor_cases.json) (`test_model_donor.py`, `shared_cases_test.mjs`). |
| What the page reads of the user's models (reads only): the listing, a model's page record (its facts, its slots' materials resolved as the Build resolves them and drawn at each slot's glow strength, its collision solids and, for a mode and cell, what one placement does to the tiles and cover round it) and its files by content digest under `/cache-assets/` (its mesh at scale one written by `mesh.py`, each slot's texture the exact mip blocks the Build writes), a missing or deleted model's 404 with what is kept of it; never the assets folder itself; `LiveAssets`, the store read as a build's capture is, for a prefab's box | [`asset_page.py`](tools/viewer/asset_page.py) (`listing`, `model`, `tiles`, `answer`, `file_path`, `page_arrays`, `glb_of`, `solids_of`, `slot_material`, `control_material`, `live_scalar`, `LiveAssets`), behind `viewer.py`'s `handle_assets` and `translate_path`; [`test_asset_page.py`](tools/viewer/tests/test_asset_page.py), the scale twin held by [`model_scale_cases.json`](tools/viewer/tests/model_scale_cases.json). |
| A placed model on the page: its asset's record read once a page, its mesh drawn (one geometry for each asset and signed scale, made on the page from the one at scale one), its box until its files come or for a missing asset (dashed and hatched), its template (its donor chosen in this map, `from` a hint), a size's or a mirror's change of its numbers (`generated.scale`, never `sizeBy`), its collision solids for the ground reads, a project's models read ahead, the Models tab's picture and placing | [`model_wiring.js`](tools/viewer/web/model_wiring.js) (`modelMeshes`, the glTF loader's wrapper app.js makes once; `createModelWiring`). What is pure about it (its scale and keys, its triangles at a scale, Size and Mirror in its numbers, its words) is [`made_models.js`](tools/viewer/web/made_models.js) (`made_models_test.mjs`); its section of the piece panel [`model_panel.js`](tools/viewer/web/model_panel.js); the Add panel's Models tab [`models_tab.js`](tools/viewer/web/models_tab.js); the browser check [`browser_models.py`](tools/viewer/tests/browser_models.py). |
| The page's writes to the user's models: a bounded upload into the store's `.workshop/uploads` under an id the server issues (a file's name never chooses a path; size and free space checked while it streams; four at most), its check (what the reader found, or its refusal with code, place and remedy, the upload then dropped), its import, a model's save at the revision it was read at (409 with the current one), Save as new, duplicate, favourites, delete into recovery and restore; each named in the editor log as `asset` | [`asset_writes.py`](tools/viewer/asset_writes.py) (`receive`, `check`, `import_upload`, `discard`, `save_edit`, `duplicate`, `star`, `delete`, `deleted`, `restore`, `answer`), behind `viewer.py`'s `handle_assets`; [`test_asset_writes.py`](tools/viewer/tests/test_asset_writes.py) (research/editor-contracts.md section 27a). |
| What the user's assets add to a map, on disk and in the game's memory, worked out one way: a placement's forecast from the asset's cached exports (`model_weight.weigh`) and each slot's material instance as long as the install's control (`instance_bytes`), a document's forecast box (a placement's light from the last Build's table where its asset and scale are the same, else left out and said), the measured box of a build's manifest `assetWeight` (never worked out again), one asset's card, the provisional limit `WARN_MEMORY` and the cheapest remedy | [`asset_weight.py`](tools/viewer/asset_weight.py) (`forecast`, `instance_bytes`, `placements`, `forecast_box`, `measured_box`, `asset_box`, `last_manifest`, `answer`); the map maker's [`model_forecast.py`](tools/mapmaking/model_forecast.py) imports `forecast` from it; [`test_asset_weight.py`](tools/viewer/tests/test_asset_weight.py), the agreement of forecast and build in `test_placed_models.py` (section 27b). |
| The Open window's Assets side and the Import a model window: the user's models as cards (picture, size, triangles, weight, placements here), find box and chips, Rename, Duplicate, Delete and Restore under the cards, Import and a drop zone; the upload with its progress and Cancel, what was found or the refusal and its remedy, name and tags, Import | [`asset_library.js`](tools/viewer/web/asset_library.js) (`createAssetLibraryWindow`), [`asset_import.js`](tools/viewer/web/asset_import.js) (`createAssetImport`), made by [`map_menu.js`](tools/viewer/web/map_menu.js); their requests [`asset_api.js`](tools/viewer/web/asset_api.js) (the upload alone an `XMLHttpRequest`, for its progress); their words [`asset_words.js`](tools/viewer/web/asset_words.js) (`asset_words_test.mjs`); the browser check of the library's first import to a Build [`browser_assets.py`](tools/viewer/tests/browser_assets.py). |
| The asset view: a model open as a document over the map or prefab (kept with its selection, camera and unsaved work, back on Close): the stage (a floor of tiles, a soldier's outline, the pivot's cross), its size by handles and its pivot by a view gizmo under Snap, the pivot commands, the Collision view (a row of `views.js`, the model faint behind the solids, its hint `hints.js` `restingHint`'s), the panel's folds (the Collision fold's tiles and cover forecast, the Materials fold's glow strength drawn on the stage), Save at the revision read (the conflict's two choices), Save as new, Close, Place; its own undo steps and keys while open (`editor_state.js` `assetOpen`, read by `navigation.js`, `pointer_wiring.js`, `views.js`) | [`asset_view.js`](tools/viewer/web/asset_view.js) (`createAssetView`); what is pure about it [`asset_view_rules.js`](tools/viewer/web/asset_view_rules.js) (`asset_view_test.mjs`); a model's placements drawn again after a save `model_wiring.js` `refreshAsset`. |
| What the user's assets add, drawn: the Build options window's forecast, the Build window's measured box, the warning past the limit with its button opening the heaviest asset, one asset's Weight table | [`weight_box.js`](tools/viewer/web/weight_box.js) (`drawWeightBox`, `drawAssetWeight`), in the words of `asset_words.js` `boxWords`; called by [`build_options.js`](tools/viewer/web/build_options.js) and [`build_play.js`](tools/viewer/web/build_play.js). |
| A placed model's light layout for the page (asset library stage L3a): its page mesh's triangles in their order, each one's mesh of the Build's and its corners' lightmap coordinates at a placement's scale, worked out by the Build's own `made_model.layout` and `cut_light` and judged by its `light_key` and `light_digest`, kept once a variant in the cache; the route and its file | [`model_light.py`](tools/viewer/model_light.py) (`page_order`, `made`, `layout`, `file_path`, `answer`), behind `viewer.py`'s `handle_assets` and `translate_path`; [`test_model_light.py`](tools/viewer/tests/test_model_light.py). The Build's side is `made_model.py`'s (`cut_light`, `light_key`, `light_digest`; `model_mesh.lightmap_coords` the one rule of the coordinates) and the manifest's `modelLight` `build.py`'s (`Build.model_light`). |
| A placed model's baked light on the page (asset library stage L3a): whether a placement is lit by the last baked Build's light part by part or live and why, its light layout asked for and kept, the Model section's line, the test hook; each drawn part's vertices lit by their own cut's record | The wiring in [`model_light.js`](tools/viewer/web/model_light.js) (`createModelLight`: `decide`, which build_light.js's `plan` calls for each placement, `publish`, `stateOf`, `words`, `hook`), the rules in [`model_light_rules.js`](tools/viewer/web/model_light_rules.js) (pure: `modelLightState`, `changeOf`, `lightWords`, `REASON_WORDS`, `readLayout`, `layoutFits`, `keptCorners`, `modelBakedArrays`; `model_light_rules_test.mjs`), the drawing in [`baked_light.js`](tools/viewer/web/baked_light.js) (`modelRoot`, `modelGeometry`, a bind of refresh's `built`). The layout is the server's ([`model_light.py`](tools/viewer/model_light.py)); Bake preview takes the same bind and arrays for a model shown alone. |
| A workspace's own assets for an agent | [`asset_commands.py`](tools/mapmaking/asset_commands.py) (`mapmaker asset list`, `show`, `import`, `check`), through the store and the reader above; the skill's [models page](tools/mapmaking/skill/references/models.md). |
| The user's asset library for an agent: listed and copied into the workspace, a workspace's model offered to it and written there on the user's yes, a transfer cut short settled, and what publish, put, prefab import and needs hold a document's models to | [`asset_transfers.py`](tools/mapmaking/asset_transfers.py) (`run_editor_list`, `run_fetch`, `run_offer`, `run_recover`, `library_check`, `needs_rows`; the ties and transfers under `.mapmaker/asset-links` and `asset-transfers`), on the server's [`asset_offers.py`](tools/viewer/asset_offers.py) (`library`, `files_of`, `file_of`, `offer`: an agent's routes under `/assets/`, an offer's bundle held to its record and saved by the store) and `AssetStore.adopt` (a revision kept as another library holds it). |
| Lines and outlines in a plane: arcs to chords by a tolerance, a line simplified and offset, an outline with holes triangulated and cut into convex pieces, a line crossing itself | [`outline.py`](tools/bake/outline.py) (pure; `chords`, `simplify`, `offset`, `triangulate`, `convex_pieces`, `crossing`). |
| Tactical Preview in the page | [Selection and leases](tools/viewer/web/tactical_wiring.js), [tile addresses](tools/viewer/web/tactical_rules.js) and [batched floor and world markers](tools/viewer/web/tactical_overlay.js). |
| Movement controls | [tactical_movement.js](tools/viewer/web/tactical_movement.js) owns the mobility input, automatic reach bands and independent route pins. [tactical_routes.py](tools/shapes/tactical_routes.py) derives both cost limits. |
| Agent area checks | [tactical_scan.py](tools/shapes/tactical_scan.py) reduces pair results and verifies bottlenecks on directed links for `mapmaker tactical scan`. |
| Weighted routes and reach | [tactical_routes.py](tools/shapes/tactical_routes.py) searches stored or reconstructed links while preserving soldier actions. |
| Unit pairs | [tile_pair.py](tools/bake/tile_pair.py) combines the [tile walk](tools/bake/tile_sight.py) with [native cover and flank geometry](tools/bake/tile_flank.py). Optional height offsets lift either endpoint off its floor. |
| Tactical Preview | [Source verification](tools/viewer/tactical_source.py) and the [preview worker](tools/viewer/tactical_preview.py) serve immutable reads. [Grid](tools/shapes/tactical_grid.py) and [queries](tools/shapes/tactical_queries.py) are shared with [mapmaker tactical](tools/mapmaking/tactical_commands.py). |
| Stored floors, stopping rules and graph views | [build_tiles.py](tools/shapes/build_tiles.py) supplies BuildTiles to [build_checks.py](tools/mapmaking/build_checks.py) and read-only analysis. |
| The game's tile build worked out offline: a map's pieces as its traces meet them (their collision in world space, the flags each trace kind filters on, any property read through the archetypes to the script defaults), the box sweep, line and overlap tests; the cover rule for a tile | The pieces and the tests in [`tile_world.py`](tools/bake/tile_world.py) (`World`, `Resolver`, `solid_piece` for pieces made elsewhere); the rule, read from research/native/cover-build.md, in [`tile_rule.py`](tools/bake/tile_rule.py) (`Tiles`, `cover`; a step-out side's tests with what decided each, `step_out`, the one probe `forward_probe` and `clears_at`), pure over a world and the tile inputs (`test_tile_rule.py`); the game's sight rule inside sight radius over the static flags (the ray walk, a viewer's sources, a lane), read from research/native/line-of-sight.md, in [`tile_sight.py`](tools/bake/tile_sight.py), pure (`test_tile_sight.py`); the map maker's corner leans, which read both, in [`corner_leans.py`](tools/mapmaking/corner_leans.py); the diagonal cover finder of F-153 is the research script's alone, [`diagonal-finder.py`](research/evidence/diagonal-finder.py) (the Build took door openings for corners with it: KB-20); passes 1 and 2 of the build for a tile (occupancy, floor, standing room, the blocking bits) in [`tile_build.py`](tools/bake/tile_build.py); the link step and the ladders' links in [`tile_links.py`](tools/bake/tile_links.py); the diagonal tiles a Build's change is next to or stands on, the corners copies of the map's own pieces carry and the project's marks (and the map's marked tiles it takes the cover from), written by the Build in [`diagonal_keep.py`](tools/bake/diagonal_keep.py) (`plan` for a tile next to a change, `plan_whole` for a whole tile, `mark_cover` for a mark's corners, `find_new`, `refit`), which `native_copy.build` calls after writing the map; where a copy may carry a corner is `native_copy.diagonal_candidates`, and the project's marks as tiles `native_copy.diagonal_edit`; the tiles near a Build's changes written as the battle's rebuild will leave them, for what the game places before that rebuild runs (F-157), in [`start_tiles.py`](tools/bake/start_tiles.py), applied after the diagonal tiles by `native_copy.rewrite_tiles`. Checked against the install's maps by [`tile-build-check.py`](research/evidence/tile-build-check.py) (F-152), [`diagonal-finder.py`](research/evidence/diagonal-finder.py) (F-153), [`neighbour-links-check.py`](research/evidence/neighbour-links-check.py) (F-154) and [`whole-tile-check.py`](research/evidence/whole-tile-check.py) (F-155). |
| A rebuild volume: the tiles the battle works out again for an edit, and the tiles it must not take (a tile with diagonal cover loses it for good when rebuilt, F-149) | Made by `add_rebuild_volume` in [`native_copy.py`](tools/bake/native_copy.py), the one maker (every lane and the shell stage's grown grid call it; a copy or a hidden piece that collides with nothing, a sky dome, gets none: `collides`, F-93 and F-201); `rebuild_spares` says what a volume must leave alone, and `add_to_level` lists a volume made as several. How far a volume reaches in the game is `volume_sphere`'s rule (the brush's sphere times the largest scale, F-150): `box_reach` for a clone placed over a box, `reach_box` for the box that gives a wanted radius. The cubes that take a box of tiles and none of the forbidden ones are [`rebuild_fit.py`](tools/bake/rebuild_fit.py)'s (`fit`, `pose`, `span`: the game's rule for the tiles a volume queues; pure, `test_rebuild_fit.py`). |
| Startup work inside solid ground on cleared maps | After the initial tile write, [rebuild_ground.py](tools/bake/rebuild_ground.py) identifies the protected interior of stacked plates. It reuses the existing volumes to cover the remaining tiles with [rebuild_fit.terraces](tools/bake/rebuild_fit.py) and checks the result against the original reach. The ladder priority volumes stay in place. [build_checks.py](tools/mapmaking/build_checks.py) reads the final package for the queue count. |
| A tile's reference to an actor the Build took out of the level (its floor piece, floor volume, a link's path object, an interact point's actor): cleared after the map is written, as the game frees such an actor (F-156) | [`world_grid.forget`](tools/upk/world_grid.py) on the tile model (the elements encoded by [`world_links.encode_floor`](tools/upk/world_links.py) and `encode_interact`), [`native_copy.rewrite_tiles`](tools/bake/native_copy.py) on the written map, in the one rewrite of its tile data that also writes the tiles near the changes (`start_tiles.apply`). |
| The map's Kismet let go of the pieces an edit deletes: its variables, events' originators and object lists emptied of them, an event left with no originator switched off, read back | [`kismet_cut.py`](tools/bake/kismet_cut.py) (`cut`, `verify`), from the compiler's `kismetCuts` lane; what the Kismet names is `scene_metadata.kismet_walk`'s. |
| A streamed level copied for a variant (a mission's level, or one of Long War's patch levels: `<level>_<variant>.upk`, which only the variant's records stream): its actors moved in place or hidden, values set, arrays added, a wave set's points rewritten, what only speaks taken, a patch level's rework areas placed and scaled to the cube asked for (their brush box scaled with them) and its script cut, in one copy read back; the tile boxes a moved or hidden actor leaves and takes, a deleted hidden part of a patch level by its old box | [`stream_copy.py`](tools/bake/stream_copy.py) (`make`, with its command line's `--hide`, `--moves`, `--values`, `--adds`, `--waves`, `--clear-talk`, `--areas` (`place_areas`, `area_pose`), `--script` and `--removes`; `tile_boxes`; `test_stream_copy.py`), run by the Build ([`build.py`](tools/editor/build.py) `stream_copies` for the native edit's stream lanes, `stream_tile_boxes`, and `same_level`, which warns where the install's file of a level is not the one the export read). The script's cut is kismet_skip.py's, a wave set's wave_lists.py's (below), and an added EXALT kind's level that removes the variant's own landings as it loads (a clone of its own removal of `deleteme` for each landing's tag, chained behind it, and read back: the native edit's `streamRemoves`, KB-72) [`landing_removals.py`](tools/bake/landing_removals.py)'s, with intro_chain.py's `Graph` (a sequence's nodes cloned and relinked). |
| A Long War patch level's script switched off, or changes of it cut out, in the variant's copy of the level (the patch levels plan, Part E): each way into a change led to where it leads out (a link written None, pointed on, or links added for a fork), the events switched off for a script off, read back (what the events reach, every other op and property as it was) | [`kismet_skip.py`](tools/bake/kismet_skip.py) (`skip`, `verify`; `test_kismet_skip.py` on made-up levels and the install's), run by [`stream_copy.py`](tools/bake/stream_copy.py)'s `--script` for the native edit's `streamScripts` lane; the record it takes is section 21's, the census of every cut over an install `tools/upk/audit_patches.py --cut`. |
| What of a map's script only speaks (the talk rule: an event whose chain reaches nothing but narration and flow, across the levels loaded with the map), the levels that hold nothing but talk, and what a clear of the triggers takes by it in the map's own level and a mission's level | [`kismet_talk.py`](tools/viewer/kismet_talk.py) (`read_level`, `walk`, `plan`, `talk_only_level`, `read_world`; `test_kismet_talk.py` on made-up levels and the install), read by the Build ([`build.py`](tools/editor/build.py) `talk_plan`, `talk_clears`) and the export (`export.talk_counts`, export 51); a mission's level copied with what only speaks taken is [`stream_copy.py`](tools/bake/stream_copy.py)'s (`--clear-talk`), an event switched off `native_copy.switch_off`'s, the one writer of an event's `bEnabled`. |
| A Long War patch level's script taken apart into the changes it makes (the patch levels plan): the walk of its Main_Sequence with each output's and link's index, the rule, the record; the classes its choosers take by class, and what a chooser takes an actor by on the export's records | [`patch_script.py`](tools/viewer/patch_script.py) (`read`, `walk`, `Reader`, `chooser_classes`; `test_patch_script.py` on made-up levels and the install), on the action table [`patch_actions.json`](tools/viewer/patch_actions.json), the one home of what each sequence op class of the patch levels does; called by the export for each patch level (`export.stream_layers`, with `class_parents` and `chooser_fields`, export 59). The census over an install is the research tool `tools/upk/audit_patches.py`, which takes its walk and rule from it; the form is [research/editor-contracts.md](research/editor-contracts.md) section 21. |
| A mission level's wave sets given other reinforcement points: a wave system's sets, waves and groups read and a group's destinations written anew inside them, each tag around a changed list sized again, the rest kept byte for byte; a stage's points shared out among each wave's groups | [`wave_lists.py`](tools/bake/wave_lists.py) (`read`, `rewrite`, `share`, `stage_lists`; on props.tags), called by [`stream_copy.py`](tools/bake/stream_copy.py)'s `--waves` (`rewrite_waves`, read back by `check_waves` through mission_metadata.wave_sets), which the Build runs for the native edit's `streamWaves` lane (`test_stream_copy.py` `WaveLists`). |
| A fracturing piece's fragment columns in the map being grown: read, a column given new lists, carried with its copy, edited for the pieces an edit hides and copies | [`frac_columns.py`](tools/bake/frac_columns.py), which takes the struct array helpers it shares with the building floors and the effects' lanes from `native_copy.py`. A made piece's columns worked out from its fragments (F0's rule on the world's axes, a turned wall's along its own line, the slabs' cells) are [`frac_walls.py`](tools/bake/frac_walls.py)'s (`columns`, `turned_columns`, `slab_columns`). |
| A lighting texture a copy or a made piece gets of its own: the box of an atlas a copy reads, a texture of a chosen size (cropped from a source's bake, or blank), a lightmap's or shadow map's coordinates moved into it; what a map's lightmaps weigh | [`lightmap_textures.py`](tools/bake/lightmap_textures.py) (`crop_box`, `cropped_texture`, `blank_texture`, `moved_record`), used by `native_copy.lighting_boxes` and `frac_walls.own_light`; [`lighting_size.py`](tools/bake/lighting_size.py) weighs a map's (smaller built maps plan, F-151); the texels of a built map's lighting textures that no record reads, set to zero for the compress pass, are [`unread_texels.py`](tools/bake/unread_texels.py)'s (`plan`, `check`; the Build's `texels`, F-274). |
| A turned sun's baked shadows: the pieces wholly in its old shadow that it reaches given shadow maps of their own before the relight, every shadow map of it on a piece the level lists traced from nothing (the debris volume's pieces too), its map of the level made again (its frame, its importance volume's box, its depths), the lighting samples' marks, as fixed-size edits for the relight's write and read back | [`sun_bake.py`](tools/bake/sun_bake.py) (`own_shadow_maps`, called by `native_copy.build` before the relight, on frac_walls' helpers for a piece's own shadow map: `dominant_shadow`, `own_shadow_size`, `shadow_map_export`, `irrelevant`, `set_shadow_refs`; `dome_actors` and `sky_domes`, the sky domes left out of the pass as casters and receivers, by native_copy's `sky_dome`; `whole_map_jobs`, `light_frame`, `importance_box`, `light_box`, `level_depths`, `level_map`, `map_edits`, `sample_marks`, `level_edits`, `verify`), run by relight.py `--sun-turned` (a hook in `run_pieces` for the jobs, in `main` for the edits, which `write_record` hands to `lightmap_writer.run`'s `edits`); the tracer is [`shadowmaps.py`](tools/bake/shadowmaps.py)'s (`fresh_shadow_map`; `dominant_receivers(debris=True)`), the readers [`lighting_records`](tools/upk/lighting_records.py)' (`dominant_shadow_map`, `shadow_info_places`, `light_volume`, `mark_edits`). Its rules against the install's maps are `tools/upk/audit_suns.py level-rule`'s and `turn`'s (F-195 to F-197). |
| A folder of this computer kept out of what is shared (a map pack's texts, a build folder's manifest, the editor log, a bug report) | [`folder_scrub.py`](tools/viewer/folder_scrub.py) (`scrubber`, `scrubbed`). |
| The editor log: a session's file of events (what was done, what went wrong, how long things took), written and scrubbed behind one lock, the older sessions tidied, the server's requests written or counted, its jobs, its failures and what it prints, the page's posts taken; the reader (`editor_log.py read`) | [`editor_log.py`](tools/viewer/editor_log.py) (`Log`, `start`, `write`, `request`, `server_error`, `read_source`, `summary`; `test_editor_log.py`). A runner writes a job's start and end with `editor_log.write('job', ...)`, which does nothing where no server keeps a log (a command line, a test); a new kind or field goes into [research/editor-contracts.md](research/editor-contracts.md) section 18 in the same change. |
| Save a bug report: the zip of the user's words, the logs, the setup and its checks, the project with its draft and its last build's files, kept under its size, and shown in Explorer | [`bug_report.py`](tools/viewer/bug_report.py) (`BugReports`; `test_bug_report.py`); the build's files are `BuildRunner.report_files`'s ([`builds.py`](tools/viewer/builds.py)). |
| The editor log on the page: an event written by any module (`logEvent`), a busy step timed (`beginStep`, `endStep`: busy.js), an open timed with its steps (`openTimer`), an edit hub run timed (`hubRun`: edit_hub.js), a frame's times (`frameDrawn`: the draw loop); the events posted to the server, and what no module says listened for (the page's and the console's errors, long tasks, the files an open fetched, the view and the selection changed) | [`editor_log.js`](tools/viewer/web/editor_log.js) (`createEditorLog`, made first in app.js; the queue and its functions are the module's own, so a module writes an event by importing `logEvent`); its rules, thresholds and the report window's words in [`log_rules.js`](tools/viewer/web/log_rules.js) (pure; `log_rules_test.mjs`, which also holds that every `gizmo.record` names its step with `label`). A new undo step gives its `label`; a new kind or field goes into the contract's section 18. |
| Save a bug report's window (the ? menu's Save a bug report…, the build window's button) and Settings' Record in detail | [`bug_report.js`](tools/viewer/web/bug_report.js) (`createBugReport`), its rows' words in [`log_rules.js`](tools/viewer/web/log_rules.js) (`reportRows`); the browser check is `browser_editor_log.py` (`browser_smoke.py --only editor-log`). |
| A line of the game's config, and a field of a `DefaultMaps.ini` record | [`mapsini.py`](tools/viewer/mapsini.py): a record's fields and streams read and written by `field`, `unquoted`, `set_field`, `slot_streams`, `add_stream` and `drop_streams`, on a line of bytes (the install) or of text (the Build, the map list, the export), blanks around `=` read as the game reads them (KB-11); a record's mission by [`maplist.record_kind`](tools/viewer/maplist.py). The streams a build's records leave out are `drop_for`'s, by its manifest's `dropPatches` (every Long War patch level: `drop_patches`) or `dropStreams` (the levels the project switches off), which the Build's records and every install path read through it (installs.py for Play in game, Install and the lab's installs, deploy_fixture.py; `drops_of` for a caller that hands the fields on). No other module writes a pattern for a record's field. |
| A file replaced whole: a project, a record, a picture, an index | [`atomic_files.py`](tools/viewer/atomic_files.py): `write_bytes` or `write_text` (a temporary file beside it, then a replace tried again while another program holds the file a moment), or `replace` for a temporary file the writer filled itself or a file it moves aside; `write_once` for a folder several writers fill with the same files while the page may read them (a donor map's library pieces: `export.py` `Exporter(shared_folder=True)` and `put`, `texture.export_texture`'s `keep`), which keeps a file that is there. The writer keeps its own lock, flush (`sync`), read-back and error words. No other module of `tools/viewer` replaces or renames a file itself but `export.py` and `publication.py`, which move folders (`test_atomic_files.py` scans for it and lists them with their reasons; KB-10), and the Build's replaces of the map in `build.py` go through it too. |
| An agent's tools for made shells (the made shells plan): the game's kit pieces read as shapes, a piece cut by a plane or its plan at a height, each stretch of the cut with its slot, material and texture coordinates; a piece's open edges (each one's plane, size, profile, runs between corners, the piece cut square to it, and what closes it), which edges of some pieces fit which, the texels a unit of its surfaces and lightmap | [`tools/shapes`](tools/shapes): [`kit.py`](tools/shapes/kit.py) (`section`, `outline`, `edges`, `sockets`, `density`; the readers `read_install` (gen_mesh.read) and `read_cache` (the export's scene.json and mesh file), `material_info` (a slot's texture size and colour), `neighbours_in_map`; `draw`, `draw_edges`; its tests on made-up meshes in `tools/shapes/tests`, their meshes in `kit_fixtures.py`). Shipped with the map maker, which runs it (`mapmaker shapes kit`); it writes nothing but its JSON and its pictures, into a folder it is given. |
| A family of kit pieces as numbers for an agent (a building or a box of a map): its module, wall top and crest, its curves' radii, its materials' shares, its repeated details and how often they come, a plan picture | [`tools/shapes/kit_family.py`](tools/shapes/kit_family.py) (`family`, `read_family`, `module_of`, `curve_radii`, `draw`; `kit.py kit` runs it). |
| The band catalogue: each kit material's bands (the rows or columns of its texture the kit's pieces use, a band's world height, the way it runs, its repeat), measured from the ship and alien base kits; a material's bands drawn on its texture | [`tools/shapes/bands.py`](tools/shapes/bands.py) (`measure`, `build`, `load`, `band_at`, `show`; `KITS` names the kits and their maps), its catalogue [`tools/bake/looks/bands.json`](tools/bake/looks/bands.json) (made by `bands.py build`, a field a line, shipped as the other look tables are, read by `make.catalogue_band`; checked by `tools/bake/tests/test_band_catalogue.py`). |
| Made shapes' numbers made by an agent: profiles (lines, arcs, fillets, offsets, mirrors, the ready ones, one read off a piece), paths (polylines, arcs, rounded rectangles, the loop round some tiles, an offset path, a piece's open edge), parts (sweep, turn, plate, loft and openings as numbers), a part cut where floors change (F-87), the record on a donor checked by the compiler's own rule and built as the Build builds it | [`tools/shapes/make.py`](tools/shapes/make.py) (`line`, `arc`, `fillet`, `offset`, `mirror`, `bullnose`, `cove`, `batter`, `from_piece`; `polyline`, `arc_path`, `rounded_rect`, `loop_round`, `offset_path`, `from_piece_edge`; `sweep`, `turn`, `plate`, `loft`, `opening`; `cut_for_floors`; `Skins`, `catalogue_band`, `shell`, `record`, `check_record`: `made_edits.MadeEdits.shell_valid` and `made_shell.build_all`). |
| A made part fitted to the game's pieces by an agent: carried on along a piece's open edge with the piece's own section and its texture running on, a loft between two edges, an open edge closed by a plate or cap, a seam covered by a strip, a sweep's end met to a wall's plane | [`tools/shapes/fit.py`](tools/shapes/fit.py) (`carry_on`, `bridge`, `close`, `cover`, `meet`; `turn_of` inverts `made_shell.rotator`); a met end's plane is the sweep path's end option `plane` ([`made_shell_sweep.py`](tools/bake/made_shell_sweep.py)). |
| A built map's drawn shape as an agent's shape checks read it: the drawn rule (every shown mesh component, whatever it does with shadows), its triangles with their pieces, materials and texture coordinates, rays that say what they met, open edges, envelopes, the building floors with their lists, what a check looks at (a prefab test's shift into prefab space) | [`tools/shapes/geometry.py`](tools/shapes/geometry.py) (`read_scene`, `drawn_components`, `Scene`, `Rays`, `open_edges`, `Envelope`, `buildings`, `load`): its triangles through `shadows.caster_triangles` with its own list, its rays through `shadows.Occluder.first_hit`. `tools/shapes` is an agent's tool, shipped with the map maker and run through it (`mapmaker shapes ...`), tested on made-up scenes in `tools/shapes/tests`. |
| An agent's shape checks on a built map or prefab test (leaks, seen backs, open edges, pieces through walls, flicker, bad triangles, seams, facets: G1 to G8), their findings, report and sheets of pictures | [`tools/shapes/check.py`](tools/shapes/check.py) (`run`, one function a check: `leaks`, `backs`, `open_edge_findings`, `through_walls`, `flicker`, `bad_triangles`, `seams`, `facets`); the play checks (P1 to P7) in [`tools/shapes/play_checks.py`](tools/shapes/play_checks.py), on `tile_links`, `tile_world` and `tile_rule`; the texture and light checks (T1 to T5, L1 to L4) in [`tools/shapes/texture_checks.py`](tools/shapes/texture_checks.py) (`densities`, `t1_stretch` ... `l4_sun`, `raster`, `StoredLight`), on the made pieces' texture and lightmap coordinates against the game's pieces of the map, the stored lightmap texels through `lightmap_textures` and `lightmap_encode`; whether a made thing belongs (F1 against its kit's numbers from `kit_family`, F3 a second pair of eyes' brief, F4 the objections list in each report, F5 where it stands: a gap under its edges, headroom under it) in [`tools/shapes/belong.py`](tools/shapes/belong.py). |
| An agent's making tools for made ground (plateaus, terraces, ramps, faces' profiles, mounds, uneven ground, rough, paint by slope, the foot laid to the map's ground, dressing), the game's ground read as ground (the map's heights and level line, a piece's tops, faces, roughness and straightness), and the ground role's play checks (P8 to P12) | [`tools/shapes/land.py`](tools/shapes/land.py) (`plateau`, `terraces`, `ramp_along`, `cliff`, `bank`, `mound`, `uneven`, `rough`, `paint`, `meet`, `dress`, `record`; A7's numbers); [`tools/shapes/kit_land.py`](tools/shapes/kit_land.py) (`heights`, `level_line`, `measure`, `land`; kit.py's readers); [`tools/shapes/ground_checks.py`](tools/shapes/ground_checks.py) (`grounds`, `p8_levels` to `p12_edges`, run from check.py). Tested on made-up numbers, tiles and links in `tools/shapes/tests`. |
| Pictures of a shape drawn by rays for an agent: the turntable, the battle camera's views (its numbers read from the game's script defaults: research/made-shells-camera.md), eye height, side by side, the inspect looks, a plan of floors and cover | [`tools/shapes/sheets.py`](tools/shapes/sheets.py) (`Camera`, `render`, `turntable`, `game_cameras`, `cutaway`, `inspect`, `plan_picture`, `sheet`). |
| EXALT placement, diagonal marks and patch edits | [map_features.py](tools/mapmaking/map_features.py) lists targets for the features command and implements the corresponding change operations for both patch apply and Doc.feature. |
| Matching before and after views on a review | [visual_review.py](tools/mapmaking/visual_review.py) uses the existing camera and sheet tools and reads the exact play evidence stored with each attempt. |
| Offline validation across one save and build attempt | [map_validation.py](tools/mapmaking/map_validation.py) calls the existing command handlers and records their results in validation.json. |
| A command of the map maker (`mapmaker <words>`) | A family module in [`tools/mapmaking`](tools/mapmaking) with `add_commands(commands)`, named in `mapmaker.FAMILIES` (which is also what the release ships): its `run(args)` returns a `Result` and raises `Stop` for a refusal. Arguments are plain words (a `.cmd` launcher mangles `| ^ & %`). Today: the workspace's own in [`mapmaker.py`](tools/mapmaking/mapmaker.py); maps, prepare, library, `scene buildings` in [`game_scene.py`](tools/mapmaking/game_scene.py) and the rest of `scene` in [`scene_study.py`](tools/mapmaking/scene_study.py); `new` and the prefabs' page steps in [`page_steps.py`](tools/mapmaking/page_steps.py), [`prefab_commands.py`](tools/mapmaking/prefab_commands.py); `sources`, `looks` in [`piece_sources.py`](tools/mapmaking/piece_sources.py); `generate` in [`map_generator.py`](tools/mapmaking/map_generator.py); `compile`, `build`, `runs` in [`map_runs.py`](tools/mapmaking/map_runs.py); `settings` in [`map_settings.py`](tools/mapmaking/map_settings.py); `shots` in [`map_pictures.py`](tools/mapmaking/map_pictures.py); the checks in [`project_checks.py`](tools/mapmaking/project_checks.py), [`cover_checks.py`](tools/mapmaking/cover_checks.py), [`play_checks_map.py`](tools/mapmaking/play_checks_map.py), [`build_checks.py`](tools/mapmaking/build_checks.py), [`weight_checks.py`](tools/mapmaking/weight_checks.py); `shapes` in [`shape_commands.py`](tools/mapmaking/shape_commands.py); `fetch`, `diff`, `upgrade`, `publish`, `put`, `patch` in [`project_patch.py`](tools/mapmaking/project_patch.py), their document operations pure in [`patch_ops.py`](tools/mapmaking/patch_ops.py); `prefab fetch`, `prefab list --editor` and `fetch-map` (the user's library, read only) in [`editor_reads.py`](tools/mapmaking/editor_reads.py). |
| What a generator may write (a record of a project or a prefab) | A method of [`map_doc.py`](tools/mapmaking/map_doc.py) `Doc` or [`prefab_doc.py`](tools/mapmaking/prefab_doc.py) `Prefab`, writing the document's own record (research/editor-contracts.md) and nothing the page computes; what the page must do is a step of [`page_steps.py`](tools/mapmaking/page_steps.py) through the page's test hooks (`viewer_api_names.json`). A sample of it in the skill carries the `api` mark, which `test_skill_texts.py` holds to the real methods. |
| The map-making skill, the workspace's starter texts, an example | [`tools/mapmaking/skill`](tools/mapmaking/skill) (the one copy: a workspace gets copies, managed by `mapmaker skill update`), [`templates`](tools/mapmaking/templates), [`examples`](tools/mapmaking/examples) (listed in `EXAMPLES.txt`, never imported by what ships). Every `mapmaker ...` a text shows is a line the parser takes (`test_skill_texts.py`). |
| A tool folder on the import path | [`paths.use()`](tools/paths.py), at the top of the module. |
| A test's shared records and helpers | Its suite's fixtures module: [`viewer_fixtures.py`](tools/viewer/tests/viewer_fixtures.py), [`tools/bake/tests/fixtures.py`](tools/bake/tests/fixtures.py), [`editor_fixtures.py`](tools/editor/tests/editor_fixtures.py), [`upk_fixtures.py`](tools/upk/tests/upk_fixtures.py) (a suite without one makes one, named for the suite). One more than one suite needs: [`tools/tests/shared_fixtures.py`](tools/tests/shared_fixtures.py) (the DefaultMaps records, a made-up mesh, a made-up package), which each suite's fixtures module imports it from. |
| An environment variable a test or a tool reads | `ENVIRONMENT` in [`run_tests.py`](tools/run_tests.py), with what it does and what happens without it (`run_tests.py --help` prints it), in the commit that reads it. |
| A rule both the page and Python need | A JSON file both read, or a case file both sides' tests read ([`shared_cases_test.mjs`](tools/viewer/tests/shared_cases_test.mjs) lists them). |

Three places take no new code, only what joins the modules: [`app.js`](tools/viewer/web/app.js), the compiler's
`Compiler` class, and the copy tool's `native_copy.build`. A new area gets a new module and a row here.

## 3. The rules

Each rule is here because breaking it cost something. The reason is given with it, and the editor review's finding
where there is one.

### Shape

- A module is named for the one thing it does: an area of the page, an edit family, a file format. What the release
  ships is never in a module named as an audit, a fixture, an experiment or a test of the code: the config lines once
  lived in the lab's `deploy_fixture.py`, so the release shipped it (finding 53).
- New code goes into the module that owns its area. A new area gets a new module. app.js, the `Compiler` and
  `native_copy.build` take only what joins the modules: they grew past every size when everything was added to them
  (app.js to 12,792 lines, `native_copy.build` to 544), and had to be taken apart.
- Keep files to about 1,500 lines and functions to about 150: past that, code gets hard to read whole. These are
  guidance, not limits (section 4). When a change makes a file or function grow well past them, see first whether
  the new code is a module or a function of its own.
- A function with more than about eight parameters takes a record instead. `Build.__init__` took 22 and
  `native_copy.build` 30, and every caller had to name them all (findings 23 and 51).
- An object's state is made where the object is made, with a comment saying which step fills it. It is never made by
  first use through `getattr` with a default: such state is invisible until it breaks (finding 23).

### One home

- A rule, a constant or a reader of a format is written once. Before writing a reader, a walker or a writer, look for
  the one there is: `props.tags`, `decomp.read_chunk`, `package_edit.write_edited`, `mapsini`, `atomic_files`; on the
  page `api.js`, `storage.js`, `constants.js`, `dom_words.js` and `piece_records.js`. Copies drift apart and each fails
  differently (findings 52, 55 and 56; of the writers of whole files only the install's ledger and config writers
  tried a refused replace again, KB-10).
- A rule both the page and Python need lives in a JSON file both read, or has a case file both sides' tests read. It
  is never copied by hand with no test (finding 55).
- A model file is read by `model_file.read` alone, and the user's assets are written by `asset_store.AssetStore`
  alone: an import, the Build, the page and `mapmaker` take the same checked result, so a file one of them takes the
  others take too, and every write of an asset goes through one lock and one journal. What is made from an asset lives
  in the cache under its content digest, so the assets folder holds only what the user gave and an upgrade or a
  cleared cache loses nothing.
- Code never decides by the words of a message. An error that code reads carries a code: words get rewritten
  (finding 55). The server shows what a Build runs from the Build's own `running: <label>` line (`Build.tool`), not
  from the command line it echoes.

### The page

**Rendering resources.** Detaching an object and discarding its source are separate events.
Release only what the owner created. Never dispose an arbitrary subtree.

| Owner | What a borrower may keep and when it ends |
|---|---|
| [Light guides](tools/viewer/web/lights_view.js) | [Lights wiring](tools/viewer/web/lights_wiring.js) replaces emission shapes and reach lines independently, using `releaseGuide` on the old private lines. Marker resources survive a change or cancellation. |
| [Scene pieces](tools/viewer/web/scene_pieces.js) | Instances borrow geometry, paint buffers and materials. Painted wrappers share the source index and attributes. The paint cache and animated uniform records live with the scene. Only private skeletons lose their bone texture on detach. |
| [Baked light](tools/viewer/web/baked_light.js) | Each part borrows its source. Refresh releases detached parts, replaces build wrappers and counts users of live wrappers. Reset drops the maps and build. Wrapper disposal first unlinks shared buffers. |
| [History](tools/viewer/web/gizmo.js) | Commands retain roots for undo and redo. [Clipboard](tools/viewer/web/clipboard.js) owns temporary stands and ghosts. A new command drops the redo branch. Detaching must allow the same roots to be drawn again. |
| [Compressed files](tools/viewer/web/texture_file.js) | Pending reads and live samplers count as users. Failure or disposal releases one claim. The last removes the source. Scene tables evict a rejected promise only if still current. |
| [Picture batches](tools/viewer/web/precache_pictures.js) | Pause new previews, wait for active panels and new records, then release settled additions unused by the world. Keep pending loads, placed pieces, base materials, program samplers and effect textures. A cancelled late effect picture releases its own preview. |
| [Placed models](tools/viewer/web/model_wiring.js) | An asset's mesh at scale one is read once and kept while the page is open; each signed scale's geometry is made from it and kept in the scene's geometry table, shared by every placement of that size. A box's mesh and the boxes' materials are its own. Slot materials and textures go in the scene's tables by their ids (one texture a key: [compressed files](tools/viewer/web/texture_file.js) claim it). A root drawn anew takes the new parts and leaves the old ones to the tables. |
| [Asset view](tools/viewer/web/asset_view.js) | Owns its stage (the floor, grid, soldier and pivot cross, made again for each model opened, the old geometry released), its collision solids (released when drawn again), the faint copies of the model's materials the Collision view draws it in (released when another model opens and on Close), its size handles and their materials, kept while the page is open. A slot's glow strength it sets on the page's material record (`scalars.EmsValue`) while the model is open, the saved one put back on leaving. The model it shows borrows a placement's parts (`previewGroup`) and leaves them to the scene's tables. The map's roots it puts aside are kept, never released, and go back on Close. The Assets side's card pictures are 2D canvases the Models tab paints. |
| [Placed models' baked light](tools/viewer/web/model_light.js) | A light layout is read once for each asset's content and signed scale and kept while the page is open; every placement of that variant reads the one. A baked placement's parts borrow their source geometry as any build wrapper ([baked light](tools/viewer/web/baked_light.js) owns the wrappers: `modelGeometry`), their baked attributes their own, shared by the parts of one placement that share their vertices; refresh, a new Build and reset release them as the other build wrappers. |
| [Post chain](tools/viewer/web/post_chain.js) | Owns target allocation, resize and release. A pass restores transient renderer and world state even on error. The page waits for the last warm-up before releasing idle targets. Capture restores its own hidden objects. |

**State.** Each piece of the page's state (a module-level `let`, or a collection changed in place) has one owner
module, which declares and exports it. An imported name is a live binding that cannot be assigned to, and a copy of a
value goes stale, so:
- other modules read it through the import, a live binding that sees each new value;
- they give it a new value only through the owner's setter, `set<Name>` (`setSelected`, `setProject`, `setGroups`).
  Where the area that owns a value has a `set<Name>` of its own that also draws, the owner's plain setter is
  `set<Name>Value` (`setStageValue`, beside map_grid.js's `setStage`). A counter taken one step at a time has a
  `next<Name>()` beside its setter (`nextCopySerial()`, `nextChooseToken()`);
- a collection (a `Map`, an array) is changed in place through the import as it is.

What one area alone uses lives in that area's module, inside its factory (the document session's `navigating`); a
module made after it that reads it is given a getter the factory returns (the build queue's controller's `state`,
which the project manager reads), never a copy of the value. What several areas use lives in [`editor_state.js`](tools/viewer/web/editor_state.js), grouped by
the area that owns it, each group's comment saying who reads or sets it: the scene and its roots, the selection, the
project open and what it keeps (groups, buildings, the map's size, the clear and its landing zones, missions, picture,
spawn rules), the document session's state and drafts, Play in game's, the prefab builder's document, the edit hub's
memo of one edit event, the clipboard and the Add panel's lists, other maps' pieces as read, which view is on, and the
state of each view or tool that the keys, the pointer handlers, the draw loop and the test hooks read or set. New
shared state goes into its area's group there.

A write turned into a setter's call keeps its moment: a value taken from the browser's storage as the page loads is
given by the setter's call where the value was declared (`setAreaShown(recall(AREA_SHOWN) === '1')`); a setter whose
write sits inside an expression gives back what it set (`setWavePlayer`: `player = setWavePlayer({ ... })`); a
logical assignment is the same test with the setter's call (`lineCollision ?? setLineCollision(new Map())` sets it
only when it is null).

app.js declares only the state its own wiring reads: the sun's shadows' timer, the draw loop's clocks and the Map lighting mode's `applyLighting`, which `startScene` sets. New
state never goes there. An assignment to an imported name throws only when its line runs, and no browser check runs
every line: `web_names` (section 5) finds one, and a change that moves state searches for writes to the moved names
left behind.

**Factories.** A module that needs functions of other areas is made by a factory, `create<Area>`, that takes them as
one argument object and destructures it, so the code in it calls them by their own names. It returns the functions
other areas call, and app.js destructures them under the same names, so their callers read as they would anywhere.
What a module can import it imports, and is not given: a pure module's export (`dom_words.js`' words,
`piece_records.js`' `isStream`, `fromOf` and `sourceKey`, `modal.js`' `modalOpen`), a constant (`PL`) or shared state
(`editor_state.js`' `builder`). A value given is the one it had when the factory was made (a later value of a `let`
never reaches it), and a parameter of the same name hides the module's own import (follow-ups 3.23 and 3.8). Some
plain exports are still given (`scene_pieces.js`' `actorPose`, `groups.js`' `memberOf`, `map_grid.js`' `gridOrigin`
and others): a change to such a factory imports them.
app.js makes each factory after the functions and objects it is given:
- A function made further down in app.js (a `const`, or one a factory made later returns) is given as a function that
  calls it, since it is not made yet: `select: (id, add, keep) => select(id, add, keep)`. So is a function app.js keeps
  in a `let` (`applyLighting`). A value that is not a function (a constant such as `SESSION`, or one a factory
  returns, such as box select's `PICK_SLACK`) cannot be called through: the factory that needs it is made after it.
- Two factories that call each other (the prefab builder's session, whose save opens the Save as prefab dialog, and
  prefabs saved and placed, whose Save saves the builder) are made one after the other, the first given the second's
  functions as functions that call them.
- What a factory sets up as the page loads (a handler set, a listener added, a dialog or a layer made) runs when it is
  made, so its place in app.js is the order in which the page sets things up. Listeners on one target are called in
  the order they were added, and three.js breaks ties in its drawing order by the order materials and objects were
  made. A change that moves a factory checks that no code between its old and its new place sets a handler on, or
  listens to, the same targets, and that what it makes earlier or later draws as before.
- A factory that sets nothing up as the page loads (it declares functions, and at most makes plain values: a table, a
  vector) can go anywhere, so it is made where the fewest functions must be called through: the scene's pieces before
  the gizmo, the first code given their functions; the selection after the Buildings view, the last factory whose
  functions it calls; the views' switching after the selection; Delete and Reset after Break and Repair.
- A factory whose listeners' order with others' matters is made where those listeners belong: navigation.js, whose
  camera keys and editor keys listen on the document and the canvas, is made last, after every factory whose functions
  the keys call.
- An object that areas made at different places share (the landing zones' layer, the floor-box outline of a clip, the
  group chip) is made in app.js before the first of them and given to each.
- An area of several modules is made in its code's order: the made pieces' base, `made_handles.js`, then their looks,
  drawing, panel sections and Break, each given the functions of those made before it directly and those of the ones
  made after it as functions that call them.
- app.js's comment above each factory says what the area is and why it is made where it is.

The order app.js makes them in:
0. the editor log (`createEditorLog`), as soon as there is a renderer, so an error while the page opens is in it;
1. the scene's pieces, the gizmo, the map's families, the loading overlay;
2. the Flags group (after the group chip it is given), the hints and the busy mark, other maps' templates, Level snap,
   the groups, Align;
3. the handles, the header's menus (before the first area given `showPop`), Save a bug report (given `showPop`,
   before Build and Play, which is given its window), the Lights view, Prepare;
4. the document state, the document session, the piece status, the prefab builder's session, prefabs saved and
   placed, the map menu, Build and Play;
5. the dialogs (the first run's setup, the file dialog, the build queue's controller, the project manager, Game maps,
   Cache everything), then the Project menu, which is given them;
6. the floor listings, the Map grid (after its pointer listeners, which take the press first), Game look with its Build light controller, Clear map;
7. the Spawns, Effects, Landing zones and Buildings views, the selection, the views' switching, Select all of a kind;
8. the cover blocks, the clipboard, the made pieces (base, looks, drawing, panel, Break), Delete and Reset, the
   cutaway;
9. `open` and `startScene`; then event wiring including `createPointerWiring`, the Add panel's browsers, the wheel's stepping (before navigation,
   whose wheel asks it first), navigation and the draw loop.

**Opening a scene.** As a map or a prefab opens, app.js's `startScene` calls each area's part of the scene in a fixed
order, and does little else: the page's title and the Map lighting mode made, the Map menu's items, the landing lines
read (Clear map's `readLandingLines`), the play area drawn, the lighting mode's buttons (`lightingModes`), the mission
asked for chosen, the scene's pieces built (`buildPieces`), the map's families used, the buildings set, the lights and
effects made (`buildLights`, `buildEffects`), the lights' button, the header's Mission picker (`startMissionPicker`),
View options' patch helpers (`sceneViewOptions`), the pieces placed, the Floor picker and the camera framed, baked light
reset (`startBaked`), the view lit (`applyMapLighting`), the shaders compiled and the look warmed (`warmLook`).
Then the ground grid, landing zones and spawn markers are drawn, the spawn rules read, the import notes and the
gizmo's Linked button shown, the installs requested, the map's export checked (`prepareOpened`), and the
prefab builder's page dressed (`builderPage`) or the project asked for opened. Then it makes the test hooks and calls
the hub's `checkHub`. A part keeps its place in that order, and is given what `startScene` worked out before it (the
streamed objects, the families' answer, the server's map list) as its parameters.

**The edit hub.** A panel registers its refresh with the edit hub ([`edit_hub.js`](tools/viewer/web/edit_hub.js)); it
is not called by name from another area. After an edit, an undo or a selection, the hub's `edit` run calls each area's
refresh (its panel or section, a button's state, a mark in the view) in the order `RUNS` lists them, whatever order
the modules are made in. So an area's module can be made anywhere, and a new refresh is a name put in `RUNS` where it
must be called and one `onHub(run, name, refresh)` in its module's factory.
- A refresh that returns `STOP` ends its run, and those after it wait for the next (the selection, which runs the hub
  itself; a building's box that cannot be turned; the cutaway's select).
- A refresh that needs what another worked out in the same run is one refresh with it (piece_status.js's
  `piece-status`: the pose fields and the edit status share the pose and the count of changes).
- Where another area's refresh must be called in the middle of one, it is a run of its own that the one runs: `drag`
  (the lights following a gizmo handle held, between the pose fields and the end of the edit's run), and the select
  runs, which `select` runs at each place it fills the piece panel for what is picked, given what it has there (the
  root picked, its source, the chips' row): `select-sections`, `select-none`, `select-light`, `select-cover`,
  `select-piece` and `select-chips`.
- Where an area's change must keep other areas up, it runs a run named for what happened rather than calling them by
  name, their refreshes in the order the page called them: `scene` (app.js's `sceneChanged`: the cutaway, the ground
  grid, where made walls meet), `landing-zones` (the zones drawn), `clear` (a clear, a Delete or Reset all done or
  undone: the lights drawn), `cleared` (the cleared mark set: the header's Mission picker, the lights drawn, the
  cutaway, the ground grid, the zones), `project-missions` (Reset all's missions set again: the Mission picker),
  `mission` (the header's mission picked, or changed with its choices: the lights drawn, the spawn markers and their
  gizmo, the cutaway), `zone-edit` (a landing zone edited: the ground grid, the cutaway), `spawn-box` (a no-spawn
  volume's box dragged by the Buildings view's face handles: the spawn markers) and `snap` (the snap setting: the
  selected piece's grid chip). The area's own refresh is its own call (the zones drawn before `zone-edit`).
- What is state (the sun's shadows asked for, the groups' pieces to be worked out again, the Effects view's redraw
  asked) is set directly, before the run when none of its refreshes reads it (the Effects view's redraw before
  `mission` and `cleared`). A statement between two refreshes that the later one reads cannot move: the earlier refresh
  then stays a call by name, and `RUNS`' comment says why (none does now: follow-up 3.30).
- Every name `RUNS` lists has its refresh registered: `startScene` ends with the hub's `checkHub`, which throws (the
  page says it could not open, and the browser checks see the error) when one has none, and the hub's node test reads
  the page's modules for one `onHub` of each name, and for a `runHub` of each run. A run would pass over a lost
  registration without a word. The hub is a module of its own, not part of editor_state.js, so that its node test can
  import it.

**Records.** An added thing's record is written only through `piece_records.js`'s `recordOf` and read only through its
`optionsOf`. A writer gathers what it knows of the thing (a unit: its names, source, components, pose, links, state,
recipe, a cover block's, a light's or an effect's own fields) and hands it to `recordOf`, which gives the fields in
the one order every writer writes. The saved files' bytes and a project's saved key (`stateKey`, which compares
records as text) follow that order, so it changes only on purpose. A reader hands the record to `optionsOf` and makes
the root from what it gives. Where the writers differ, the difference is the unit's (a prefab's records have no `id`)
or the path's (`recordOf(unit, 'prefab')` puts a recipe light's values before its pose). The node test's cases
(`piece_record_cases.json`) are the writers' and readers' records on every kind of piece.

**Modules.**
- A module's top level only declares, so the order of imports means nothing; what must run at the start runs from a
  factory or from `startScene`. No module imports app.js: a module that needs app.js's functions takes them as one
  argument object when it is made.
- A rule, a record or a sentence is in a pure module with a node test. The wiring of a panel is beside it and has a
  browser check in the table of checks. A hook a browser check uses is on `window.viewer`: it is made in `test_api.js`
  from the modules' exports (the shared state and the pure modules' functions imported, each a live binding; what
  app.js's factories return given as one argument object), and its name is in the recorded list
  (`viewer_api_names.json`), so that a move that loses a hook fails the `api-names` check.
- The server is asked through `api.js`, the browser's storage through `storage.js`. `call` is for a request whose
  failure is an error (it throws the server's words), `ask` for a read whose failure the page takes as none (it gives
  null), `sendPng` for a PNG sent. What stays a plain `fetch` reads what these cannot: a picture read as a blob
  (`map_picture.js`, `prefabs.js`), the wave's range probe (`effects_wiring.js`, and `map_settings.js` for the
  background sound: one byte asked again, for the server's words on a wave the browser could not play), the
  scene's layout read with its progress (`loading.js`), a texture file of the game's blocks read as bytes for
  the GPU (`scene_pieces.js`), a lightmap's atlas read as bytes or as a blob, from a Build's folder or the map's
  (`baked_light.js`), and a placed model's light layout file read as bytes (`model_light.js`; its record through
  `call`).
  The node test `one_home_test.mjs` holds the list: a new plain `fetch` fails it until it is named there with its
  reason, and here (follow-up 3.28). `storage.js` keeps what the browser keeps (`recall`, `remember`, `forget`) and
  what the tab keeps while it is open (`recallSession`, `rememberSession`, `forgetSession`), each catching a storage
  that is missing or blocked; the same test finds `localStorage` and `sessionStorage` nowhere else (follow-up 3.20).
- A count with its noun and a name's last part come from `dom_words.js` (`plural`, `short`). The same test finds them
  declared nowhere else but in the variants it names, each saying how it differs (follow-up 3.22).

### The compiler and the Build

- An edit family is a class in a module of its own, with its tables and its state. It reports through the compiler's
  `error`, `warn` and `note`, so the report stays one report (`spawn_edits.py`). It takes the tables and helpers it
  shares with the compiler from `compiler_tables.py` and never imports the compiler, so a family can be read, tested
  and moved without the rest of the compiler (section 4).
- The native edit is the contract between the compiler and the Build. A new lane is added in one change to the
  compiler's spec, `native_split` (`native_edit.py`), the copy tool and the Build.
- Where the map places an actor is read by `native_copy.placed_pose`: its own Location and Rotation, else its
  archetype's, as the game and the export read them. `Package.own` answers what an actor saves itself, which is what
  the Build asks when it decides what to write (a turn that does not change is left to the archetype). A piece placed
  from an archetype saves no pose of its own, and a box, a carried move or a base read with `own` stood at the origin
  or unturned (findings register F-108, F-317).
- A reader of package bytes checks its bounds and refuses (a `ValueError` saying what it met). It never reads on: a
  damaged or modded package then fails in one place with a reason. A package's summary and tables are read by
  `upkinfo`, which refuses a count, a string or a reference that does not fit; an export's native data is read through
  `Package.native`, which stops at the export's end; a chunk header, a map's or a bulk payload's, by
  `decomp.read_chunk` (KB-9). A writer goes through `write_edited` and reads back what it wrote (finding 52). A
  read-back may take the blocks the file keeps from its source (their packed bytes the source's at the same place)
  from the source's decode and decode only the rest: the growing writer's does (`decomp.decompress_written`,
  follow-up 1.1).
- Tagged properties are walked by `props.tags` (`props.read_tags` for a list) and by nothing else in what ships: a
  walker keeps only what it does with each property (its values, its rules), and a module whose callers catch an
  error of its own turns the walk's `ValueError` into that error (the viewer's `FormatError`, `typed_props`'
  `WalkError`). About sixteen walks once read the bytes each its own way, some with no
  bounds checked (finding 52). The research tools that do not ship keep walks of their own. In the same way a mesh
  component's LOD records and a bulk record have one reader, `native_fields`' (`mesh_lods`, `lod_record`,
  `lightmap_record`, `bulk_record`), which gives each value with its place; a module that needs another form of
  them makes it from that reader's record, and keeps any check of its own beside it (`lighting_records.bulk_meta`
  refuses a negative count). Three readers once wrote Enemy Within's licensee branch three ways. Bytes of the map
  being grown are read by it too, their references held to the grower's objects (`frac_walls.lod0` and
  `GrownObjects`, follow-up 3.11).
- Whatever a piece's relit images depend on is in the piece cache's key. A key that misses an input gives a stale
  piece that looks right (finding 42).
- The material index's record of a package is made from the package's bytes alone, kept by its SHA-256 and the
  format's version. What an entry takes from anything else (the shader cache, a texture cache's identity) is an
  input of the merge, recorded in the index's `inputs` and in each texture's digest, so a changed input re-merges
  without reading a map again, and `stale` can say what changed. An input left out of both would give an entry
  that reads as current (finding 42's lesson, for the index).

### Imports and folders

- A folder goes on the import path through `paths.use()`, which puts it there once, at the top of a module. A shipped
  function never changes `sys.path` itself (section 4). Python file names stay unique across the repository and
  take no standard or installed module's name (`tools/repo/tests/test_names.py`), so which file a name finds never
  depends on the path's order (finding 54).
- What the release ships does not import the lab, the research tools or a test (finding 54).
- A folder comes from the settings, an argument or the repository; never from one computer. Documents and notes write
  placeholders such as `<cache>`, `<LWR install>` or `<lab>`.

### Tests

- What is pure has a unit or node test. What is wired has a browser check. A reader of a format has a test on a
  made-up package that needs no install, besides any check over installed maps.
- A suite's shared records and helpers are in its own fixtures module, and no test file imports another: a test
  that imported another's helpers ran only beside it, and could run its tests twice. Each test file runs alone
  (`python -B -m unittest discover -s tools/<suite>/tests -p <file>`). A helper made of a test class's methods (the
  play tests' game installs, a server with a prefab library) is a mixin there, which a class takes as a base before
  `unittest.TestCase` or method by method; a mixin is no `TestCase`, so no importer runs tests of it.
- What more than one suite's tests need is in [`tools/tests/shared_fixtures.py`](tools/tests/shared_fixtures.py),
  which each suite's fixtures module names. No suite puts another suite's tests folder on the path or reads a file
  from it; a case file that a node test and a Python test both read is the exception ("One home" above).
- A test that cannot run says why it skipped, and a selection that runs nothing fails. A test checks the code of the
  checkout it runs in.
- Every environment variable the tests and the tools read is listed in `run_tests.py`'s `ENVIRONMENT`, with what it
  does and what skips without it, and the README gives the ones for running the tests on another setup.
  `test_run_tests.py` fails on a variable read and not listed. A variable names one thing: a test that needs another
  package of the install names a variable of its own, or takes it from the folder `XCOM_COOKED` names
  (`labpaths.install_map`).
- A refactor is checked by equal outputs (section 5). A change of behaviour is checked by a test that failed before it.
- A bake test class that builds packages shares one build among tests whose edits do not meet
  ([`fixtures.SharedBuild`](tools/bake/tests/fixtures.py): each test reads its own edit's part, inside a sub-test named
  for the edit; an edit that fails to apply fails its own test alone; classes of one module share builds through
  `fixtures.ModuleBuilds`), and keeps one build with one edit for each kind of edit, so a fault that shows only when an
  edit is alone, or only beside others, is still caught.

### Changing things

- Move, then change: never both in one commit.
- What a change leaves unused goes out with it. No parameter, option or branch for a case nobody has.
- Measure before making something faster, and write the numbers in the ledger entry.
- A comment says why, in words that stay true. It names no line number and no private plan.

## 4. Sizes, and the rules a test holds

### Sizes

About 1,500 lines a file and 150 a function are guideline sizes, not limits: no test fails on them, and nothing lists
exceptions. A larger file or function is fine when it has a reason, such as a table, a format read whole, a test file
of many cases, or a run that reads best in one piece. The same goes for app.js's module-level state and top-level
functions: new ones belong in the module that owns their area, but nothing counts them for you.

`python -B tools/repo/tests/test_structure.py --sizes` lists what is over the guideline sizes, largest first, and
app.js's counts of `let` statements and top-level functions; the two numbers are `guideline sizes` in
[`tools/repo/structure.json`](tools/repo/structure.json). It measures:
- Python's functions and methods by their syntax tree, from `def` to their last line, with their nested functions;
- the page's top-level functions by their text;
- a page module made as a factory (`createX`, which declares its functions inside and returns them) by each function
  it declares, since a factory is a module made as a closure;
- functions only in what the release ships (the modules and page files `tools/release/make_release.py` lists), and
  files among every tracked Python file and page module.

The 15 December 2026 snapshot has 19 files and 21 shipped functions over the guidelines.
`app.js` has five module-level `let` statements and 18 top-level functions. The library service
and the browser runner are below the file guideline. The restore and selection coordinators are
below the function guideline. Check the live report before choosing a new boundary.

| File | Lines | Responsibilities |
|---|---:|---|
| [`tools/bake/native_copy.py`](tools/bake/native_copy.py) | 5,077 | Package reads, cross-references, copies and writes share a growing destination. |
| [`tools/editor/tests/test_compiler.py`](tools/editor/tests/test_compiler.py) | 4,110 | Compiler fixtures and cases for multiple edit families. |
| [`tools/editor/tests/test_build.py`](tools/editor/tests/test_build.py) | 3,321 | Build fixtures, orchestration and failure cases. |
| [`tools/editor/build.py`](tools/editor/build.py) | 2,862 | Build stages, configuration and output records. |
| [`tools/editor/compiler.py`](tools/editor/compiler.py) | 2,695 | Coordinates edit families and still handles base and added pieces. |
| [`tools/release/guide/take_shots.py`](tools/release/guide/take_shots.py) | 2,517 | The guide’s screenshots and their setup sequences. |
| [`tools/bake/relight.py`](tools/bake/relight.py) | 2,333 | One lighting run with shared component and piece caches. |
| [`tools/bake/tests/test_native_copy.py`](tools/bake/tests/test_native_copy.py) | 2,252 | Copy and package fixtures and cases. |
| [`tools/mapmaking/project_patch.py`](tools/mapmaking/project_patch.py) | 2,241 | Project transfers, review, conflict handling and command registration. |
| [`tools/viewer/installs.py`](tools/viewer/installs.py) | 2,191 | Installed packages, configuration and the change ledger. |
| [`tools/bake/frac_walls.py`](tools/bake/frac_walls.py) | 1,750 | Fracturing wall preparation and package updates. |
| [`tools/viewer/viewer.py`](tools/viewer/viewer.py) | 1,702 | CLI, server lifecycle and area handlers. Handler.ROUTES specifies dispatch order. |
| [`tools/bake/tests/test_frac_walls.py`](tools/bake/tests/test_frac_walls.py) | 1,661 | Cases for wall records, fragments and assemblies. |
| [`tools/bake/wall_measure.py`](tools/bake/wall_measure.py) | 1,619 | Reads the complete fracturing mesh format to measure wall looks. |
| [`tools/viewer/tests/browser_walls.py`](tools/viewer/tests/browser_walls.py) | 1,619 | Wall placement, shaping, materials and controls in the browser. |
| [`tools/bake/frac_wall.py`](tools/bake/frac_wall.py) | 1,591 | Fracturing mesh construction and records. |
| [`tools/editor/made_edits.py`](tools/editor/made_edits.py) | 1,541 | Compilation of authored shapes and their surface settings. |
| [`tools/viewer/web/app.js`](tools/viewer/web/app.js) | 1,511 | Creates the editor areas in order, opens scenes and schedules frames. |
| [`tools/shapes/check.py`](tools/shapes/check.py) | 1,507 | Shape checks share one scene and report. |

The largest remaining functions mostly perform ordered edits or read whole records. The command
registrations describe several commands together. Keep the order and shared state explicit
when splitting any of these.

| Shipped function | Lines |
|---|---:|
| [`tools/editor/native_edit.py`](tools/editor/native_edit.py) `native_split` | 264 |
| [`tools/bake/native_copy.py`](tools/bake/native_copy.py) `build` | 244 |
| [`tools/bake/buildings.py`](tools/bake/buildings.py) `edit` | 230 |
| [`tools/editor/compiler.py`](tools/editor/compiler.py) `Compiler.spec` | 225 |
| [`tools/bake/frac_walls.py`](tools/bake/frac_walls.py) `add_walls` | 221 |
| [`tools/bake/native_copy.py`](tools/bake/native_copy.py) `clone_copies` | 213 |
| [`tools/bake/native_copy.py`](tools/bake/native_copy.py) `main` | 200 |
| [`tools/bake/shell.py`](tools/bake/shell.py) `equip` | 200 |
| [`tools/editor/compiler.py`](tools/editor/compiler.py) `Compiler.add` | 198 |
| [`tools/bake/native_copy.py`](tools/bake/native_copy.py) `clone_assembly` | 191 |
| [`tools/bake/transplant.py`](tools/bake/transplant.py) `stage_edit` | 189 |
| [`tools/editor/build.py`](tools/editor/build.py) `Build.package` | 184 |
| [`tools/viewer/effects_metadata.py`](tools/viewer/effects_metadata.py) `describe` | 175 |
| [`tools/editor/group_edits.py`](tools/editor/group_edits.py) `GroupEdits.groups` | 169 |
| [`tools/mapmaking/project_patch.py`](tools/mapmaking/project_patch.py) `add_commands` | 168 |
| [`tools/editor/build.py`](tools/editor/build.py) `Build.compile` | 166 |
| [`tools/editor/building_edits.py`](tools/editor/building_edits.py) `BuildingEdits.buildings` | 165 |
| [`tools/viewer/web/material_program.js`](tools/viewer/web/material_program.js) `programGlsl` | 160 |
| [`tools/shapes/make.py`](tools/shapes/make.py) `from_piece` | 156 |
| [`tools/bake/native_copy.py`](tools/bake/native_copy.py) `edits_in_place` | 153 |
| [`tools/viewer/manager.py`](tools/viewer/manager.py) `_pack` | 153 |

### What the structure test holds

[`tools/repo/tests/test_structure.py`](tools/repo/tests/test_structure.py) (the repo suite) holds the rules below,
with its lists in `structure.json`. Each failure names its rule and this section. The files are the ones Git has or
would add, so a new file counts before it is committed. `python -B tools/repo/tests/test_structure.py --root <folder>`
checks another checkout, such as a scratch copy, and prints its problems by rule.

### The page's imports

No page module imports `app.js`: a module that needs app.js's functions takes them as one argument object when it is
made. No import cycle among the page's modules beyond those listed under `page cycles` (each listed as its modules'
sorted names). There are none today.

### What ships imports

No module the release ships imports a module of the lab, the research tools or the tests, beyond those listed under
`shipped imports`, each with its reason. `not shipped` names those modules by path pattern. There are none today.
Nor does one import an example of the map maker (`tools/mapmaking/examples`, structure.json's "an example"): an
example is a user's script, copied into a workspace and run from there.

### The import path

No function in what the release ships changes `sys.path` itself (a call of its `insert`, `append`, `extend`,
`remove`, `pop` or `clear`, or an assignment to it), beyond those listed under `path changes`, each with its reason.
Today they are `paths.use` itself, `looks.measurer`, which puts its own folder on the path before it imports a
look's measurer by name, and `map_generator.load`, which puts a generator's folder first so the script can import
helpers lying beside it. The test does not hold `paths.use()` calls: fourteen shipped ones are inside functions
(a folder already on the path is left where it is, so they are harmless). New code calls `paths.use()` at the top of
its module, as section 3 says.

### Compiler families

A module listed under `compiler families` does not import the compiler. The list holds the families (section 1),
each of which takes the tables and helpers it shares with the compiler from `compiler_tables.py`, and the other
modules split off the compiler, since none may import it either: `compiler_tables.py`, `native_edit.py` and
`piece_lookup.py`; and a family's own helper module, `wall_posts.py`. A family or module moved out of the compiler is
listed in the commit that moves it.

### structure.json's form

`structure.json` is sorted, with one entry a line (two-space indent, as `json.dumps(..., indent=2, sort_keys=True)`
writes it). Changes to different entries then merge without a conflict.

## 5. Changing the structure

Move, then change. A move changes nothing else: the moved code is the old code, and a step's stated substitutions
(`self.` to `self.c.`, a write to its owner's setter) are the only differences. A behaviour change found on the way is
a commit of its own with its own ledger entry. A function that cannot move without a change of behaviour stays where
it is.

The tools that show a move changed nothing:
- [`tools/repo/moved_code.py`](tools/repo/moved_code.py) `<base commit> <old file> <new file> [--subst OLD=NEW ...]
  [--subst-file <json>] [--names ...]`: each moved Python function's syntax tree, or JavaScript function's tokens (a
  page factory's functions included, as `createX.f`), is the old one's, after the move's stated substitutions
  (`--subst-file` holds [OLD, NEW] pairs, for an OLD holding `=`). Use it for every move.
- `tools/editor/tests/build_outputs.py`: the quick and baked Builds of its project inputs (its `INPUTS`), which
  together hold every lane of the native edit and take the Build's routes into the relight, compared byte for byte.
  Record on the commit the change starts from (in a scratch worktree of that commit), record on the change, and
  compare. Use it for a change to the compiler, the Build, the copy tool, the
  package tools or the relight.
- `tools/editor/tests/compile_record.py`: every compile the editor suite makes (spec, report and native edit),
  recorded and compared. Use it for a change to the compiler.
- `tools/viewer/tests/web_names.py`: no undefined names, unused bindings, duplicate import sources or
  assignment to an imported name (a write that must go through its owner's setter). A moved function's missing
  import, or such a write, throws only when its line runs. It runs ESLint from a scratch folder (it needs node and
  npm), by hand: `run_tests.py` does not run it. Use it for a change to the page.
- The `api-names` browser check (`browser_smoke.py`, against `tools/viewer/tests/viewer_api_names.json`):
  `window.viewer`'s names unchanged. Use it for a change to the page.
- `python -B tools/run_tests.py <suite> --times`: the slowest tests and classes. Use it before and after making a
  suite faster.

## 6. A checklist for a change

For every change, including fixes, answer these questions during design and before committing.

1. How does a fresh agent [find and use the changed behaviour](#support-for-agents-in-the-installed-editor)
   through the shipped launcher, help or API and skill?
2. Does it work on new and existing maps and prefabs wherever relevant, with the same rules, diagnostics,
   permissions and protection for unrelated edits?
3. Which test exercises the result through the agent interface? For a fix, does it catch the original failure?
   Check the affected shipped examples, workspace updates and release files too.
4. Does the ledger entry give the discovery path and evidence, or explain why there is no agent impact?
   Missing support for a changed task leaves the work unfinished.

Before a commit that adds a module, a function longer than a screen, or a reader or writer of a format:

1. Does one exist already (section 3, "One home")?
2. Does it go where section 2 says? If the table has no row, add the module and the row.
3. Is its pure part apart from its wiring, and tested?
4. Is the same rule needed on the other side, the page or Python? Then one file both read, or a case file.
5. Did it make a file or a function grow well past the guideline sizes (section 4)? Then see whether the new code
   is a module or a function of its own.
