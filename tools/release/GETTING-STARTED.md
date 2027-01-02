# XCOM Map Workshop

A map editor for XCOM: Enemy Within. Open a game map in your browser or press **M** and choose **New map…**
to start from scratch. Move and copy pieces, add buildings and landing zones, and bake the lighting.
Build a variant of a game map or give your project its own campaign identity with **Independent map**.

**Upgrading from 1.0.1?** Keep your projects, prefabs and original map files. Workshop prepares
each map again on first open. Use **Add → All maps → Refresh** to see what remains when props break.
Check existing **Break together** groups before rebuilding. Replace affected installs and export fresh packs.
If you're coming from 0.11.1, back up projects and prefabs before saving. Version 0.11.1 cannot open the new files.
For the edits you can take into the game, see [What builds](#what-builds).

**The user guide** is `User Guide.html`, beside this file: every control explained with pictures, typical tasks,
and what the editor can't do yet. Setup offers to open it when it finishes; later it is in the Start menu
(**XCOM Map Workshop guide**) and in the editor's **?** menu.

## Check a map before playing

**Tactical Preview is a work in progress (WIP).** Open **Views → Tactical Preview** (Shift+V).
For edits, save and build first. A quick build works.
Inspect a target, then hover or click a shooter. Choose Movement under the same row to try a route.
The predictions read intact package data and exclude mission scripts. See Tactical Preview in the guide
or use `mapmaker tactical --help` in an agent workspace.

## What you need

- Windows 10 or 11, 64-bit.
- XCOM: Enemy Within with **Long War Rebalance**. **Plain Enemy Within** works too.
- A browser: Edge, Chrome or Firefox.
- Some free disk space: the editor keeps each map you open (about 50 to 200 MB each) in
  `Documents\XCOM Map Workshop\cache`.

Everything else comes with it: its own Python, the packages it needs and the 3D library. You need no internet
connection and no Unreal tools.

## Setting it up

1. Run **XCOM-Map-Workshop-<version>-Setup.exe**.
   - The installer isn't signed yet. If Windows says "Windows protected your PC", choose **More info → Run anyway**.
   - **Upgrading:** close the editor's window first (and wait for a running build to finish). Setup replaces the
     editor's own files, which a running editor holds open; it asks you to close the editor if it is still running.
2. Follow its pages:
   1. **Licence:** the MIT licence.
   2. **Destination:** where to install the editor. By default it goes in your own user folder
      (`AppData\Local\Programs\XCOM Map Workshop`) and needs no administrator rights. Setup also offers to install
      for all users, in `Program Files`.
   3. **Your XCOM: Enemy Within game:** the game folder, the one that holds `XEW`, usually
      `...\steamapps\common\XCom-Enemy-Unknown`.
      - Setup fills it in when it finds the game in Steam; **Browse…** picks another.
      - It says whether that folder is Long War Rebalance or plain Enemy Within, and won't go on with a folder that
        isn't a game.
   4. **Shortcuts:** a desktop shortcut if you want one; there is always one in the Start menu.
   5. **Finish:** start the editor straight away and open the user guide, if you like.

   Setup writes the editor's settings to `Documents\XCOM Map Workshop\settings.json`. Nothing goes into the game.
   Your projects, builds and prefabs default to the editor's folder when it is writable. Existing libraries in
   Documents are kept available on upgrade. **Game install and checks…** shows the folders in use.
3. Start the editor from the Start menu (**XCOM Map Workshop**) or the desktop shortcut.
   - It opens in your browser at `http://127.0.0.1:8768/`.
   - Keep its window open while you work; close it to stop the editor.
   - The editor runs only on your computer: nothing is sent anywhere.

**Without the installer:** the release also comes as a zip.
- Unpack it anywhere and run **XCOM Map Workshop.cmd**.
- On its first start the editor asks for the game folder in the browser (the same choice as Setup's page).

To switch game folders, open **Settings → Game install and checks… → Change install**.
Pick a folder or use **Browse…**, then select **Use this install**. Expand **Checks** for setup details.

## New in this version

Each of these has its own section in the user guide, most with pictures.

**New in 1.1.2**

- Adding EXALT missions to **Friends in Low Places** now keeps the blue EVAC outline
  under Zhang's waypoint. Other maps also keep the grounded Skyranger parts and effects
  their original missions use.
- **Map authors** should rebuild affected variants, then use **Export pack** again.
  **Players** need the updated pack. Updating Workshop alone leaves installed maps unchanged.

**New in 1.1.1**

- **Export pack** records the pack name and version, the project revision used for each map and
  the Workshop version that built it. Re-export a pack to include these details without rebuilding.
- Use `mapmaker pack-info "<pack.zip>" --map <name>` to check a map from a mission log.
  You can also point it at the installed pack folder or its INI.

**New in 1.1.0**

- Select a breakable prop and its light, effect or ambient sound in a map or prefab. Press
  **Ctrl+G** and tick **Break together in the game**. When the prop breaks, the linked items switch off.
  Both build modes give new switchable lamps shadows. Choose **Bake lighting** when converting
  a static lamp to remove its old glow.
- Use **Align to → Ceiling** to hang a fixture or **Floor** (**End**) to lower it.
  The whole selection moves to the first visible surface.
- In **Add → Filters & sort**, choose an actor type or use **When destroyed** to find props
  that leave wreckage or disappear. Check cover separately.
- In **Views → EXALT**, choose **Clear EXALT** to lay out one mission again. The landing,
  evacuation area and other missions stay in place. **Ctrl+Z** undoes the whole clear.
- **Tactical Preview** opens Temple Ship, including existing builds. On Portent, you can
  place pieces on roof sections that used to look like holes.
- In **Fog & colour**, use a positive **Falloff** for haze. Zero can make height fog disappear
  in battle. To clear the air, switch off **Height fog**.
- Ask an agent to check mission triggers and sight points with `mapmaker cues` before moving
  scenery. Run `mapmaker skill update` in an existing workspace to preview the new guidance,
  then `mapmaker skill update --apply` to install it.

New in 1.0.1:
- **Rebuild affected maps** to restore red boundary stripes, walkable canopy floors and the
  correct UFO building flags. In **Spawns**, check that each **Commander's place** marker
  sits on a walkable tile inside the ship. Replace installed copies and export fresh packs.
- **Material…** previews a finish on a wall, floor, roof or ground shape in a map or prefab.
  Choose one wall face or both. For rooms, try **Wall material… → Inside** or **Outside**.
  Check the piece count, then click **Apply**. One undo restores the selection.
- **Tactical Preview** shows a ladder descent where it replaces a drop. Imported foliage
  keeps the gaps between leaves in the editor.
- **Map review** is available on request. In an existing agent workspace, run
  `mapmaker skill update` to preview the changes and `mapmaker skill update --apply` to install them.
  Use `mapmaker check cover <key>` to find unevenly resized props that could lose collision in battle.

New in 1.0.0:
- **Upgrade from 0.11.1.** Back up projects and prefabs before saving. Workshop prepares each map again
  on first use. Rebuild older maps and replace installed copies or export new packs to pick up fixes.
- **Assets → Import…** brings in a static `.glb`. Check size, collision and cover, choose a wreck
  for a breakable model and place it from **Add → Models**.
- **New map…** gives you one untextured patch the size of your starting grid. Select it,
  choose a **Look** and open **Paint**. Later grid changes leave the patch at its current size.
- **Assets → Export pack…** collects models, wrecks and materials for other map makers.
  Players only need the built map pack.
- Choose a background sound or try **Continuous rain** in battle.
- In **Build**, review the **Size breakdown** and choose the resolution of ground paint.
  With `mapmaker`, check imported assets and compare estimated sizes with the finished build.

New in 0.11.1:
- **Upgrading from 0.11.0** keeps prepared maps usable. Back up projects and prefabs before saving
  if you might go back. Version 0.11.0 cannot open files saved in 0.11.1.
- **Rebuild resized maps** made with **New map…** to fix tiles that refused moves or killed units.
  Replace installed copies and export affected packs again.
- **Durability** in the piece panel lets you set custom HP or make a piece indestructible.
  Walls and floors take the HP per fragment.
- **Align → Drop to surface** (**End**) lowers a selection onto the first visible surface in maps and prefabs.
- **Spawns** lets you copy no-spawn volumes between maps in the same tab with **Ctrl+C** and **Ctrl+V**.
- **Tactical Preview (WIP)** includes tiles freed by edits in movement ranges and routes.
- **Landing zones** now accepts **Rope** on maps that already have a fast-rope intro.

New in 0.11.0:
- **New map…** starts with a flat floor, sky, squad landing and evacuation area. Choose the dimensions,
  resize as you work and pick from seven mission types in Long War Rebalance.
- **Tactical Preview (WIP)** checks sight, cover, flanks and movement on the intact map. Press **Shift+V**.
- **Map settings → Map identity** lets a supported project use its own campaign family. Preview mission
  names and choose an Area of Operations description for the Long War Rebalance loadout screen.
- **Map → Missions…** offers seven paired Council missions across five layouts. To play Rescue Dr. Marazuki
  and Asset Recovery on Research Outpost Redux, keep the original layout as a Variant, tick those missions
  and use **Replace**. Moving a rescue squad leaves the exit in place.
- **Landing zones** lets you choose a fast-rope intro. **Project folders** let you move a batch of projects
  and search inside collapsed folders.
- **Upgrading** prepares each map again on first open. Keep a backup before saving if you might return
  to 0.10.0. Rebuild affected projects and export packs again to pick up the fixes to Covert Extraction,
  building cutaways, cover and lighting.

New in 0.10.0:
- **Make or edit maps with a coding agent.** Open **Help → Working with AI agents** for setup and sample prompts.
  Review the draft, pictures and route checks before saving the project in your editor.
- **Find an actor** with **Ctrl+F** in a map or prefab. Type part of an actor or mesh name and use ↑ or ↓ to
  frame each match. You can also click recognised actor names in a finished Build log.
- **The Size panel now accepts typed scale factors** for a single piece. Turn Snap off for an
  exact factor. When saving a selection as a prefab, you can put the copy's lowest point at ground level.
- **Settings** can remember Snap, Look and Scene in this browser. A separate switch enables saving by default
  for Play and prefab tests.
- **Faster builds** show progress as Workshop copies pieces, makes shapes and works out floors, cover and movement.
  Rebuild older cleared maps to get the fixes for save reloads and movement at the start of a battle.

New in 0.9.3:
- **The Patches view** (Shift+P): Long War's patch levels of the header's mission listed with what their scripts
  change; their hidden cover blocks and ladders moved or deleted, their rework areas moved and sized, and a level,
  its script or one change of it switched off for your map.
- **EXALT cleanup** in the EXALT view: Game rules or Keep dressing for the scenery a data recovery or covert
  extraction takes out of the map, shown as ghosts (View options) and kept or removed one piece or effect at a time.

New in 0.9.2:
- **EXALT's capture points and radar arrays drawn as their models,** where the game shows them, in every view,
  picked with a click in the normal view too, and moved in the Snap setting's steps.
- **Floor: off, closes its tile** in the Flags group, for a piece that closes the tile under it (a no-walk rock, a
  mooring hook): a click turns its Floor off and opens the tile.

New in 0.9.1:
- **Import a map** (Import… at the foot of the Open window's Maps side): a map pack's map, a converted Enemy Unknown
  map or a map you built, copied into your imported maps and then opened, built and played like a map of the game.
- **Imported maps lend their pieces** to every other map, in the Add panel's All maps, tagged Imported.
- **Hold areas by whole tiles:** a data recovery's hold areas keep to the tile lines whatever the Snap setting says,
  fill the tiles the game counts, and their capture point moves by itself within its area.

New in 0.9.0:
- **Size** (H): a piece made longer, wider, taller or smaller with white handles on its faces, and a ladder made
  taller is climbed all the way.
- **Mirror** (Alt+X, Alt+Y, Alt+Z): what is picked made its own mirror image, with Shift for a mirrored copy; whole
  buildings and the walls, floors and ground you drew too.
- **Invisible ladders** in the Add panel's Invisible kind: a climb with nothing to see.
- **A data recovery or a covert extraction added to any map** (Missions…), placed in the new **EXALT view**
  (Shift+T) from a list of what the mission needs, and its landing a tick on a landing zone.
- **The Skyranger** placed, turned and given its flight in the Landing zones view; it flies away after the landing
  unless **Stays on the map** is ticked.
- **Floors and roofs you draw hold in battle** unless **Breaks in battle** is ticked, and posts stand at your walls'
  joints.
- **The sounds effects play** (a fire's crackle) listed under Sounds, and **Landing zones** as a switch of the
  normal view.

New in 0.8.3:
- **Each face of a made wall its own look:** each face has a row in the Wall section, and Choose… opens the look
  picker with a card for each side of each of the game's walls; Match gives the wall the game's own pair again, and
  a room sets its walls' Inside and Outside at once.
- **Low scenery shows the floor the Build gives it** in the Flags group, and Floor off keeps it as the map has it.

New in 0.8.2:
- **Save a bug report** (the ? menu, and the Build window): one zip to send with a report, with what you write, the
  editor's log, the settings and the open project.
- **Smaller built maps:** every Build stores its maps compressed, as the game's own are, and Export map pack
  compresses older builds as it packs them.
- **A building's floor boxes follow Snap**, and **Blocks walking** on a piece that collides with nothing closes its
  tiles, as it does in the game.

New in 0.8.1:
- **Long War's patch levels** in Clear map: a row of its own, so a built map streams none of them, and the hidden
  cover blocks a deleted piece can leave under Long War go too.
- **A cleared map's other landings go** from the built map with their Skyrangers: build the map again.
- **The Open window says Re-export** for a map an older version of the editor read, and reads it again before
  opening it.

New in 0.8.0:
- **The Game look** (the K key, or Look in the bottom bar): the map as the game draws it, with its materials, baked
  light, fog, colour grade, sky and effects.
- **The time of day** and **Fog and colour** in Map settings: the sun or moon, the sky, the fog and the colour grade
  set by the hour or by hand, and built into the map.
- **Props built broken** with Break (B), and **a car's parts on their own** with Linked pieces off.
- **One edit for every picked light**, **Align's Turn tick**, and **Hides with its building's floor** in the Flags
  group.
- **Map packs** are a folder for LWRMapPacks, as Long War Rebalance 3.00.00 beta 18 and later read them.

New in 0.7.2:
- **Cache everything** (Settings, the gear) can draw every picture of the look picker and the Add panel's All maps
  at once, so none of them says Drawing… when it first shows.
- **A building made in the editor stays whole in the game** with the cursor on it, on every map: build its map again.

New in 0.7.1:
- **The Diagonal cover view** (Shift+C): diagonal cover placed by hand, as marks that follow their walls. The Build
  gives diagonal cover only where there is a mark.
- **One Views button** on the tool strip lists every view. **Clear map** clears the parts of the map you tick.
- **The Open window** (the M key) has a Maps side and a Prefabs side, and the header's second button names the map
  or prefab that is open. The **Add panel** can be made large, with large pictures.
- **Ctrl and the wheel** step through the pieces under the cursor. A **copy goes along** to the next map or prefab
  (Ctrl+C, open it, Ctrl+V), and zones, spawn points and marks take a piece's keys.
- **A building's own cursor floors** (the Buildings view), and **Long War Rebalance map info** in Map settings.

New in 0.7.0:
- **Walls, floors, roofs and ground at any size and angle**, sized by white handles, walls meeting in mitred
  corners, and a **Texture mapping** of your own on each surface.
- **The Snap setting governs every move, size and turn**, smooth with snap off. **Align to grid, level and game
  pose** (the piece panel's Align section, or the L key) replace Level snap and the recipe snap.
- **Diagonal cover** is shown in View options and kept by the Build.
- **Map settings…** (Map menu): the sun, moon and sky, and the map's background sound.
- **Clear map** takes the map's triggers out unless you keep them.

New in 0.6.0:
- **Walls, rooms, floors, roofs and ground of your own**, drawn from the Build menu on the Add button. The **look
  picker** gives them the look of any of the game's, and **Break** and **Repair** start the battle with damage.
- **Effects and sounds** (the Effects view) and **spawn points** (the Spawns view) are edited, and effects and
  sounds of other maps can be added.
- **Map picture…** (Map menu) sets the picture the game shows for your map.
- **Export map pack** makes a drop-in pack for Long War Rebalance 3: one folder, no file of the game changed.
- **The header's menus are sorted out:** Project and Map menus, Build and Play as buttons, the Game menu on Play's
  arrow, setup under Settings (the gear).

New in 0.5.3:
- **Piece flags** in the piece panel: Blocks walking, Gives cover, Blocks sight, Floor and Mouse picks it.
  **Select all of a kind** picks every piece with the same mesh.
- **Test squad setup** (Settings, the gear in the header): the squad every Play in game lands with; under Long War
  Rebalance up to eight soldiers, MEC troopers and SHIVs with their gear.
- **Build** in the project manager builds the ticked projects one after another while you go on editing. The
  manager is laid out again, and a map pack can carry the maps' editor projects.
- **Maps named after their project**, shown in Save, and **maps up to 256 tiles a side**.

New in 0.5.2:
- **Play in game plays the mission you pick** (the header's Mission picker), not always an abduction, and says how
  far that kind is known to work. **Missions…** (Map menu) chooses a project's missions and can add some.
- **A mission's objects** are marked in the view (View options, Mission objects), move with their group, and the
  Build warns when an edit takes the floor from under one.
- **Enable saving:** a test battle you can save and load; XCOM opens at its main menu and F5 starts the battle.
- **Cover blocks of any size**, sized by dragging their faces, and **blockers** (Cover None) that stop walking
  without giving cover.
- **Camera speed sliders** in View options and a **Pivot** button (C) for the selection's centre.

New in 0.5.1:
- **Cache everything…** (Settings, the gear) reads every piece of the game's maps ahead of use, and every map if asked,
  with a progress bar and Cancel.
- **30 levels:** maps, prefabs and the prefab test's stage go up to 30 levels high (18 before).
- **More is built:** a piece the Build can't make is left out and listed, and the rest is built; pieces of a kind
  the Build had not made before are built too. The prefab builder's **Problems** chip says what its test would say.
- **A faster editor:** large prefabs open in about a second, edits and pastes with many pieces are quicker, and slow
  steps show a bar.

New in 0.5.0:
- **Pieces from other maps:** the piece list's **All maps** lists every piece of every map in your install.
- **Prefabs:** a set of pieces, or a whole building, saved to place in any map and to pass on as a file.
- **Buildings:** the Buildings view (Shift+B) draws the floor boxes that make a roof hide and walls cut down in the
  game, for houses you put together and for the map's own.
- **Clear map** (Map menu) takes every piece off a map, to build a new one on its light and landing.
- **Map grid** (tool strip) resizes the play area with handles: larger and taller on any map, any size once cleared.
- **Landing zones** (Shift+Z): where the squad lands, moved, turned, added and deleted. **Land here** plays one.
- **Box select** (T), groups inside groups, and groups that hold lights and buildings.
- **Cover blocks that break:** a cover block grouped with a breakable piece, with **Break together in the game**
  ticked, goes when the piece is destroyed.
- **A copy by dragging:** hold Shift as you take a move handle.
- **Warnings, not refusals:** the Build now warns about most things that may behave oddly in the game and builds
  the map all the same. A ladder that isn't expected to climb no longer stops a build.

## Making a map with an AI agent

Choose **Help → Working with AI agents** in the editor for a step-by-step setup, prompts you can copy,
instructions for reviewing and saving a draft, and help with common problems. The same chapter is in
`User Guide.html` under **Making maps with an AI agent**.

An AI coding agent (Codex, Claude Code) can make a map for you from a few lines of description, with the editor's
own tools. It works in a folder of its own, a workspace, and shows you pictures and a report. It saves a project into
your editor only when you tell it to.

1. Make a workspace: in the editor's folder run `mapmaker.cmd init "<a new folder>"`, or `mapmaker.cmd init` alone
   for the default one, `XCOM map workspace` in your Documents. The folder gets the instructions the agent reads,
   the `map-making` and `map-review` skills and a `mapmaker.cmd` of its own. Run on a workspace, the same command finds it and brings
   it up to date.
2. Open your agent in that folder and describe the place and the mission, for example:

   > Make a small freight yard at dusk with a workshop and a loading apron.
   > Give the squad a sheltered route through the building and a faster exposed route outside.
   > Show me the view from the landing and both approaches before you publish anything.

3. The agent chooses a base map, writes a generator, checks the result and builds it, all inside the workspace and
   on a test server of the workspace's own. Your editor, projects, prefabs and game are not touched.
4. At handoff you can accept an optional `map-review` or ask for one later. It looks for blocked routes, cover
   that feels out of place, sight lines, empty rooms and mission problems. Ask for fixes if you want edits too.
5. When you say so, it saves the project into your editor (`publish`). Open it there, edit it, build it and play it
   as any project. For a later change, ask the agent again: it reads your saved project first and changes only what
   you asked for, keeping your edits. If you saved in between, it stops and reads again.

**Starting from the editor's folder alone.** The editor's folder has an `AGENTS.md` (and a `CLAUDE.md` that points
to it) for an agent that is only told where the editor is: it says to make or find the workspace with
`mapmaker.cmd init`, never inside the editor's folder, and to read the workspace's instructions and skill. An agent
opened in the editor's folder may read it by itself. One opened anywhere else may not, so start it with this,
putting in your editor's folder and your map:

> Read AGENTS.md in my XCOM Map Workshop folder, `<the editor's folder>`, and follow it to make or find my map
> workspace. Then make me a map: a small freight yard at dusk with a workshop and a loading apron.

**Editing a saved project.** Save it, leave the editor running and give the agent the project name.
For example, "Change the gate in Depot, keep my missions and show me the proposed edits." The workspace
includes an editing example in `examples/depot-gate`. Ask for an independent variant to keep the original
unchanged. The agent can use `mapmaker validate <key>` to check the result and report any skips. Publish
and put require the proposal reference from the preview. The agent passes that reference for you.

**Looking at a draft again later.** The report of a map not yet saved to your editor ends with how to open it again;
`mapmaker.cmd open <key>` in the workspace says it at any time: the command that starts the workspace's test server,
the address of the project there, and `mapmaker.cmd server stop` for when you are done looking.

What to know:

- **You start the test battle.** The installed `map-making` skill checks the map offline. Open the saved project,
  build it and choose **Play** to try the agent's checklist. The unattended `game-test` skill is available
  separately in the source repository and needs a dedicated lab copy of the game.
- **An agent that runs its commands in a sandbox** (Codex does) must be allowed to write in the workspace's folder
  and to reach addresses on this computer: the commands talk to the test server the workspace starts here. In
  Codex that is the workspace-write sandbox with network access on. Nothing is fetched from the internet. When
  `mapmaker.cmd doctor` can't tell whether a failure is the sandbox's (the browser not starting, this computer's address
  blocked, workspace files another session wrote that this one can't read), it says what it saw and to check the
  agent's permissions before reinstalling anything.
- **A generator is a Python script** the agent writes and the map maker runs on your computer, as any script you
  run. It lives in the workspace (`maps/<name>/generator.py`), where you can read it.
- **The agent's browser** runs in the background for pictures, starting a map, pasting a prefab and other
  page actions. `mapmaker.cmd doctor` names the first browser that passes WebGL2. Workshop tries installed
  Edge, Chrome, Brave, Chromium, Vivaldi and Opera, then any local Playwright Chromium, Firefox or WebKit
  builds. Regular Firefox works for the editor itself. Automating Firefox requires Playwright's build.
  Nothing is downloaded. To choose a browser, set `XCOM_MAP_BROWSER` to a name from this list or the full
  path to a compatible Chromium browser executable. Clear it to go back to automatic selection.
  Without a browser you can still edit and build a saved project and review changes as text.
- **After an upgrade** of the editor, run `mapmaker.cmd skill update` in the workspace to see what would change in
  the instructions and the skill, and again with `--apply`. `LESSONS.md` and everything under `maps` are yours and
  are never changed.
- **If the editor was moved**, run the new editor's `mapmaker.cmd init "<the workspace>"` once.
- **If something stops half way** (the computer restarts, a build fails), nothing of yours is lost: the workspace
  keeps every run in `maps/<name>/runs`, and `mapmaker.cmd server status` and `server stop` deal with a test server
  left running.
- **If the agent doesn't find the skill**, tell it: "Read AGENTS.md in this folder and follow the map-making skill
  it names."

## Using your own models and materials

1. In a map, choose **Map → Assets…**. Drop a static `.glb` model into the window or use
   **Import…**. The editor checks the file before saving it. For Blender, see `Models from Blender.md`.
2. Open the model to check its size, pivot, collision and materials. Save your changes, return to the
   map and press **P**. Pick **Models**, choose the model and click to place it.
   Expand **Filters & sort** to find a tag, show favourites or change the order.
3. To make a material, drop pictures on the **Assets** side of the Open window. Save the draft, then
   choose the material for a model slot or a surface on a wall, floor, roof or ground shape.
   Save a wall's look to reuse the finish while keeping each wall's dimensions, cap and openings.

**Back up your assets with your projects.** Project and prefab JSON files refer to the library by ID.
When you share an editable project, send its assets with it. A player using the built map needs only the build.

### Sharing an asset pack

1. Choose **Open → Assets → Export pack…**. Tick saved models, materials and looks. Search and switch
   filters without losing ticks. **In this map** and **Select all shown** are useful for sharing a map's assets.
2. Expand **Included automatically** to see which models and looks need each extra file. A shared material
   travels once. If a file is missing, restore it or deselect the asset that needs it and check again.
3. Choose **Review pack…**, enter a file name and click **Export ZIP**. The ZIP carries saved settings,
   models, wrecks, retained sources, picture files and the supplied licences and credits. Check you may
   share these files. A pack with several looks needs an editor that reads version 2 bundles.
4. In the receiving editor, drop the ZIP on **Open → Assets** or choose **Import…**. Review any conflicts.
   **Keep both** preserves local work and connects incoming assets to their new IDs. **Replace yours** changes
   the local asset and can affect maps that already use it. Identical content is reused.
5. Click **Import**. **Imported pack** shows the resulting cards. Choose **All** to see the whole library.
   Place models from **Add → Models** or choose the imported materials and looks on a piece. Game resources
   come from the recipient's installation.

## Using prefabs

Open **Add → Prefabs → ••• → New prefab** for a blank workspace, or choose **Save selection…** in that menu. Prefabs can
be edited, shared and placed in other maps. To share one, choose **Open → Prefabs**, select its card
and click **Export**. Leave **Include assets** checked to send the prefab, models and picture materials in
one ZIP. Check for any missing files. A JSON file alone requires the recipient to have the same assets.
In the builder, choose **Test in game…** to review the squad and lighting, then **Build and launch game**
to try the current prefab on a lit stage. When you open or place a prefab with missing pieces, the editor looks for the same
recipes in your install and warns about any it can't load. After scanning **All maps**, you can retry with
**Prefab → Find missing pieces** in the builder.

## Making a variant

1. **Choose a base map** with **Map → Maps…** or **M**. Each map appears once with its missions.
   Filter by mission or search by name or package. The first time you open a map, the editor reads it from the
   game, which takes about half a minute. To use a map from elsewhere, choose **Import…** beside **New map…**.
   Select one or more packages. The editor copies them to your library. Select **Imported** in the mission
   filter to find them. Their pieces join **Add → All maps** with an **Imported** label.
2. **Edit:**
   - **Select:** click a piece (Ctrl or Shift+click adds to the selection).
   - **Move or turn:** G moves, R rotates; drag the arrows or rings. With Snap at 96, cars, doors, ladders, vans
     and walls keep to whole tiles and quarter turns, where they build exactly.
   - **Delete:** the Delete key.
   - **Copy:** Ctrl+C, then Ctrl+V; click to place the copy. Or hold Shift as you take a move handle.
   - Press **P** to add pieces, prefabs or models. Expand **Filters & sort** to narrow the piece list.
     Click a result, then click in the view to place it. For a custom shape, choose **This map → Draw…**.
   - Press **Ctrl+F** to find an actor or mesh. Search by its displayed name or exact identifier.
   - For a destructible piece, expand **Damage** to change **Durability** or set starting damage.
   - The **?** button lists every control, and links to the user guide.
3. **Save** your edits as a project (Ctrl+S, then give it a name). Until then they are only a trial. Under the name,
   the Save window shows the map's name in the game: your project's name as one word, at most 24 characters
   (`Commercial restaurant fix` builds as `CommercialRestaurantFix`), numbered when another project or map has it.
   It stays the same once saved; **Save as…** under a new name makes a new project with a name of its own.
4. **Build** (Ctrl+B) opens the build options. Choose **Build** to save changes and make the variant.
   - **Quick build** updates pathing, cover and line of sight in seconds. Choose **Bake lighting** when
     you want the lighting and shadows to match the new layout.
   - Choose **256 px** or **512 px** for **Ground paint**. The larger size keeps more detail up close.
   - In **Size breakdown**, switch between **Memory** and **On disk** to see which custom assets cost
     the most. Use the measured package totals for actual file sizes.
   - The variant goes in the editor's `builds\<variant name>\` folder.
   - Its `README.txt` says what each file is and lists the config lines the game needs.
   - **Cancel build** stops the build and keeps the last good package.

For several projects, open **Project → Manage projects…**. A folder checkbox includes all matching
projects inside it, even when collapsed. **Whole folder** also includes projects hidden by the current
search or filter. **Select all shown** covers only the listed project rows.
Filtering keeps hidden selections. Choose **Build**, **Install** or **Export pack** and check the final count.
Install and export skip projects without a build and those still building. **Set all…** changes only maps
that support both **Additional** and **Replace**.

**Checking a map pack version.** Export pack records the pack name and version together with the
project revision and Workshop version used to build each map. Run
`mapmaker pack-info "<pack.zip>" --map <name>` with the map file name from the mission log.
You can also give the installed folder containing `XComLWRMapPacks.ini`. Older exports may show
unknown values. Check the pack's README for its version. The installed pack may have changed since
a mission began.

## Playing it

Close XCOM first. Then:

- Choose **Play** in the header. With no saved project open, Play uses the original map and ignores trial edits.
  For a saved project, **Play last build** uses the current package. To change build settings, expand
  **Rebuild first** and choose **Build and play**. When a build is required, the options are already visible.
  - Check the target game folder before starting. If XCOM's launcher appears, choose **Enemy Within**.
  - A finished build's window has **Play in game** too: it plays the build just made.
  - It copies the build's files into the game and adds one line to `DefaultMaps.ini`: a record for the variant under
    its own name, out of the rotation (and, on Long War, the landing-zone lines).
  - It keeps a backup of each file it changes, in `<game folder>\XCOM Map Workshop\`.
  - The game is started through Steam, with nothing to set up there. The game folder must be the one Steam runs.
  - While you play, the game rewrites its `XComContent.ini` with the test squad in it. The editor keeps that file
    aside and puts it back when the game closes, so leave the editor open until then (if it was closed, the file goes
    back when the editor next starts).
- To restore all records and remove editor builds and landing zones, use Play's arrow and choose
  **Game maps… → Bulk changes → Undo everything**. This also affects records outside the current filter.

With a map open and no project, Play in game plays the original map, without edits, which is handy to compare; nothing
is installed for it (but a copy of the map record for Basic Training, the tutorial's map, whose records the game
keeps switched off).

The test battle is the mission the header's **Mission** picker shows (the play window can change it): the map's
landing for it, four pods of Sectoids and the test squad. It is not a campaign mission. It can't be saved unless you
tick **Allow battle saves** in the play window: XCOM then opens at its main menu and F5 starts the battle, which you can
save and load.

Choose **Edit squad…** in Play or **Test squad setup…** on Play's arrow to set the squad used for tests.
Under **Identity & appearance**, choose each unit's kind (soldier, MEC trooper or SHIV), name, class, rank badge
and appearance. Choose equipment in the main panel and expand **Perks & stats** for individual values.
Until you save a squad, the editor uses six
squaddies. Errors (an armour with no body, a MEC without its gun) stop a play; warnings say what the game will do
with something odd. Open **Squad options** to **Export…** or **Import…** a `.xcomsquad.json` file. On plain Enemy Within and
Long War without Rebalance the squad holds soldiers only, six at most. The squad is kept in
`Documents\XCOM Map Workshop\test-squad.json`.

**Missions…** (Map menu) sets the missions a project is for: the base map's, and kinds a record alone can give
it (an abduction, a terror site, a bomb mission under Long War, a crashed or landed UFO with a UFO prefab placed). The
Build writes a record for each. A cleared map is asked **What is this map for?** when it is cleared.

**By hand:** copy the build's `CookedPCConsole` files into `XEW\XComGame\CookedPCConsole` of the game, and add the
config lines its `README.txt` lists. Getting a variant into the normal mission rotation is up to you: as built, its
records are out of rotation.

## What builds

- **Builds:**
  - moving, rotating, deleting and copying scenery, props, breakable props (windows among them) and collectibles
    (a copied UFO power core counts as loot);
  - the same for ladders, doors with a frame, cars and vans. Doors without a frame (UFO and alien doors) build
    too. A ladder climbs where its foot and its top meet floor; elsewhere it is built
    with a warning;
  - the same for fracturing walls, storey floors and roof slabs, and for physics props. A copied wall no longer breaks the pictures, shelves and neighbouring walls its original breaks, unless
    they are copied along with it in the same move. A copied floor can be walked on only where a soldier has room
    to stand: not under a duct or a low ceiling;
  - any piece can be placed freely with snap off. Ladders, doors, cars, vans, walls and floors are surest on their
    original's tile grid: tile snap (96 on the snap button) keeps them there, whole tiles and quarter turns from where
    the original stands. Off the grid they build, with a warning ("Off the grid" in the piece panel);
  - adding supported pieces from the current map or other maps, including pieces placed as prefabs;
  - cover blocks (invisible high or low cover) and invisible floors, on plain Enemy Within too;
  - buildings: floor boxes for a house you put together, and the map's own buildings moved, stretched, added to
    or deleted;
  - a cleared map, a larger or taller tile grid, and landing zones moved, turned, added or deleted;
  - lights: moving, turning, recolouring, deleting and copying the map's placed lights, changing their brightness,
    radius and cones, and adding a new point or spot light. A glowing piece (a lit sign, a machine's screen) takes
    its glow along when moved, copied or deleted;
  - walls, rooms, floors, roofs and ground of your own, drawn from the Build menu on the Add button, with any of the
    game's looks, openings and holes, and damage to start the battle with (**Break** and **Repair**);
  - effects, sounds and lens flares: the map's moved, copied, deleted and grouped with pieces, and effects and
    sounds of other maps added, with their values changed;
  - spawn points: pods, Meld points and drop-in points moved, added and deleted, and spawn rules;
  - a project's missions, its own map picture, and a map pack of several projects: a folder for Long War Rebalance
    3.00.00 beta 18 or later (copied into `CookedPCConsole\LWRMapPacks`, its lines in `XComLWRMapPacks.ini`), which
    its Install.cmd puts into any other install the classic way;
  - supported mission objects moved as a group
  - edits to Long War patch levels in **Patches** (Shift+P), including hidden cover and ladders.
- To start over on one mission, select it in the header and open **Views > EXALT** (Shift+T).
  **Clear EXALT** removes hold areas, the operative's start, radar arrays and reinforcement points,
  including copies. The landing, evac and scenery settings stay. **Ctrl+Z** undoes the whole clear.
  Use **Place**, **Add** and **+** to rebuild the layout before building. On an original mission,
  **Restore** brings back a hold or start. Tick **Show deleted** to pick and restore original arrays
  and reinforcement points.
- **Mission scenery** can be inspected. Use **Spawns** or **EXALT** to move supported mission objects.

## Known limits

- **Start a fresh mission after installing.** A tactical save from before the install ignores the new pieces' cover.
- **Check hidden cover in Patches** (Shift+P). When you move or delete all the scenery backed by
  a linked Long War block, the build removes the block. A copy does not inherit it. Check the new
  position and add cover if needed.
- **A mission's own objects can be moved, not copied or deleted.** Pick one's marker (hover the Normal view's button
  and tick **Spawn points and objectives**) and drag its arrows: it moves with its group, in the Build's own copy of the mission's stream. Under Long War the bomb and its power nodes go where its bomb rules put them anyway.
- **The squad may land on a new piece.** Keep copies off the soldier tiles, or move the landing zone (Shift+Z).
- **The editor's colours are approximate.** The game's lighting comes from the Build.
- **Choose Bake lighting for static light edits.** A Quick build can leave a removed lamp's glow
  on the floor and walls. Switchable lamps work in both modes. Their shadows stay fixed when walls break.
- **The test squad on plain Enemy Within** holds soldiers only (no MECs or SHIVs).
- **Keep backups** of editable projects, prefabs and your asset library before upgrading.
- **Removing an imported map leaves its pieces out of builds.** Projects and prefabs that place its pieces still
  open and show them, but a Build leaves each one out with a message until the map is imported again. Remove… names
  them first. Importing the same file again brings everything back.
- **A map of Enemy Unknown that was not converted for Enemy Within lends no pieces.** Its import says so.

## Where things are

| What | Where |
| --- | --- |
| Settings | `Documents\XCOM Map Workshop\settings.json` |
| Projects | `<editor folder>\projects\` (one `.json` file each) |
| Models, picture materials and saved looks | `Documents\XCOM Map Workshop\assets\` by default, shared by installed and portable copies |
| Prefabs | Beside projects by default (one `.json` file each) |
| Builds | `<editor folder>\builds\` |
| Imported maps | Beside projects by default (`Imported maps\`, one folder a map; a map removed is kept in its `.workshop\deleted\`) |
| Opened maps | `Documents\XCOM Map Workshop\cache\` (safe to delete; maps are read again when opened) |
| Build logs | `<editor folder>\builds\.work\<variant>-<time>\logs\` |
| What Play in game installed | `<game folder>\XCOM Map Workshop\` (records and backups) |
| Exporting a model from Blender | `Models from Blender.md` beside this file, and its script `tools\blender\export_for_workshop.py` |

The editor folder is where it is installed (by default `%LOCALAPPDATA%\Programs\XCOM Map Workshop`), or where you unpacked the zip.
Upgrading keeps your projects, builds and prefabs. The exceptions use `Documents\XCOM Map Workshop` instead:
- an install for all users (in Program Files, which the editor can't write to);
- projects, builds or a prefab library left in Documents by an earlier version.

`python\python.exe tools\viewer\viewer.py settings --prefabs <folder>`, run in the editor folder, sets a custom
prefab folder. Use `--projects` for projects, `--output` for builds, `--assets` for the asset library
or `--imported` for imported maps. Changing a folder setting leaves the existing files in place.
With the zip, unpack a new version over the
old folder, or move `projects`, `builds` and `prefabs` into the new one.

## Reporting a problem

Say which version you have: it is in the ? panel, in `VERSION.txt` and in each build's `manifest.json`.

**Save a bug report…** in the ? panel (or in the build window, after a build) makes one zip: what you write in its
box, the editor's log of this session and the one before (what was done, what went wrong and how long things took),
the settings with the Game install and checks, and the open project with its last build's logs. It goes into
`Documents\XCOM Map Workshop\bug reports`; **Show in folder** selects it in Windows Explorer. Send that zip, with what
you saw (a screenshot helps). The editor masks folder paths in its diagnostics. It keeps your text
and any original files you include unchanged. Review the ZIP before sharing it. Nothing is sent automatically.

When something is slow, tick **Record detailed log** in the Settings menu first. Repeat the slow step,
then save the report. Until the editor restarts, the log records requests and frame times every five seconds.

The log itself is kept in `Documents\XCOM Map Workshop\logs`, one file per start of the editor (the last 20).

## Removing it

1. Run **Game maps… → Undo everything** (the Game menu, on Play's arrow) first, if you played or installed a project
   in the game.
2. Back up your projects, prefabs, builds, imported maps and asset library. Check the folders in use
   under **Game install and checks…** before removing an editor folder or unpacked ZIP.
3. Uninstall **XCOM Map Workshop** from Windows' Settings → Apps. Your library stays on disk.
   Keep `Documents\XCOM Map Workshop\assets` if you want to use your models, materials and looks again.
   The `cache` folder beside it holds prepared maps that the editor can recreate.

## Licence

The editor is under the MIT licence (`LICENSE.txt`). It bundles Python, numpy, SciPy, Pillow, embreex, Playwright
(with its Node.js driver, greenlet, pyee and typing_extensions) and three.js, each under its own licence (`THIRD-PARTY-NOTICES.txt`). It contains nothing from the game: it reads your own install.
