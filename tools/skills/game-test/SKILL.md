---
name: game-test
description: Run an unattended game test - start the lab copy's XCOM on a hidden desktop with tools/lab/hidden_game.py, play it by console, keys and tile moves (walk soldiers to tiles, climb, go indoors, drop aliens, shoot, throw grenades, end turns), read answers from the game's log and its own screenshots, and report. One runner owns staging, play, reporting and restoration. Use when a change needs a look or a check in the real game and nobody has to play it by hand - a map loads, a piece gives cover, a tile can be walked, a ladder climbs, an effect shows - or when the user asks for an unattended, hidden, off-screen or automatic game test.
---

# Unattended game tests

[hidden_game.py](../../../tools/lab/hidden_game.py) runs the lab copy's game on a private Windows desktop: nothing
shows on the user's screen and no keyboard or mouse is taken. [GameRemote.cs](../../../tools/lab/GameRemote.cs) drives
it there. What was found out about it is in the findings register, T-43; read that entry when something here does not
behave as written.

## Who runs it

- **Use one background runner.** The requester writes a self-contained brief and checks the evidence.
  The runner does the work directly. An agent preparing fixtures or reviewing evidence never
  starts another runner. Reuse the existing permission for unattended lab checks within its
  scope. Keep the player's own installation and campaign outside the run.
  - In Codex, use `collaboration.spawn_agent` with `fork_turns="none"`, `model="gpt-6.2-sol"` and
    `reasoning_effort="high"` when available. Give the runner the checkout path and this guide.
    Use `collaboration.send_message` while it works or `collaboration.followup_task` to resume it.
  - In Claude Code, use the Agent tool with `model: "opus"` and `effort: "high"`. Continue through
    `SendMessage`. In another host use its equivalent runner and keep the same isolation rules.
- **Keep the requester informed.** The runner
  - starts one session for checks on the same build (`--serve 1800` for interactive checks),
  - appends the commands, relevant log lines, picture names and observations to `<out>\report.md` after each check,
  - reports the out folder and keeps the session available for agreed follow-ups on that map,
  - sends `quit` when the brief's batch is complete unless asked to hold for more checks.

  Close before the idle limit or before switching builds. Verify restoration before starting another map.
- The requester checks the report against the shots and log in the out folder before telling the user a thing is
  verified: the agent's words are a report, not proof.
- The brief says: the map and how it gets into the lab copy, each thing to check and what would count as passed or
  failed, the tiles or objects involved (world units, from the project or the viewer), the out folder, this skill's
  name, that each check gets one pass and at most one second take (below), and the pause protocol (on a usage limit: finish the step in hand, `send <out> quit`, write where it stood in
  `report.md`).

## How far to take each check

The agent's job is an honest first reading of everything it was asked, not a perfect one of each thing.

- **First pass: every asked check once.** Do each in the plainest way, note what the log and one or two shots show,
  and move on to the next, whatever the outcome. Nothing gets a second try until every check has had its first.
- **Second take: only for what was unclear, and only once.** A check is unclear when its first pass could not tell
  pass from fail (the shot does not show the thing, the readback was empty, the soldier ended on another tile).
  Change one thing that could settle it (another camera, another tile, another readback) and try again.
- **Still unclear after that: report it as unclear and go on.** Say what was tried both times, what was seen, and
  what would settle it. That is a complete answer; the requester decides whether to ask for more.
- **Then end the run's turn**: write the report and hand back. Do not keep the game busy polishing.

What this rules out:

- retaking a shot because it could be better framed, lit or zoomed, when it already shows what was asked;
- confirming by a second method something the first already showed;
- chasing a side observation nobody asked about (note it in a line instead);
- calling a check passed that was not seen: "unclear" and "not seen" are results, and better than a pass that
  took ten tries to produce.

Each check ends as **passed**, **failed** or **unclear**, with the evidence in a line or two.

## Before a run

- **Name the copy on every run: `--game lab` or `--game lab3`.** The lab tools (`hidden_game.py`, `lab_install.py`,
  `deploy_fixture.py`) take a copy's name or its folder (`tools/lab/labpaths.py` `lab_copy`). With no `--game` they
  take the folder Steam runs only while it is a lab copy; else they stop with a sentence naming the copies there
  and how to name one. They never pick another copy by themselves, and never the user's own copy by default.
  Steam must be running; the named copy's game must not be.
- Which copy: `lab3` (`XCom-Enemy-Unknown.Lab3`, LWR v3; its marker has `copy=lab3`), always: LWR 2.x is no longer
  tested (since 5 December 2026), so `lab` (`XCom-Enemy-Unknown.Lab`, LWR 2.x, a marker without a `copy=` line) is
  run only when the requester names it. Both are lab copies, active or parked: stage, deploy and play there freely,
  with no switch.
- **Few runs.** A session takes long: check several things in one run where one map holds them (the requester's
  project puts its edits apart on the map), and play to the points asked about, not to the win unless asked.
- `lwr3` (its marker has `copy=lwr3`) is the user's own LWR v3 copy, with their campaign, and often the folder Steam
  runs: never run, stage into or change it unless the user asks. The tools refuse it by name; only its folder
  reaches it, with a note.
- The run writes its copy into `<out>\game.txt`, so `send`, `aim`, `goto` and `listen` on that out folder need no
  `--game` (a `--game` given still wins). `send` says "note: no line read from <log>" when the log it read was not
  written since the run began: the wrong copy's log (EXP-91).
- The user may be playing another copy meanwhile (their game is started with `<lab>\bin\XComSideBySide.exe`, which
  lets it run beside a hidden run: T-52, SETUP.md section 9). Never close or touch that game or its copy; tell it
  from the run's by the exe's folder. If the tool says another copy's game holds the one-instance mutex, ask the
  user to start it with `XComSideBySide.exe`.
- For a test-slot map, follow the pack precautions below before running
  `python -B tools/lab/lab_install.py install <package folder> --game lab3`.
  Use `status` and `uninstall` with the same `--game`. Check the existing slot before staging.
  Preserve earlier deployments and restore only files and records owned by the test.
- **An independent map (a New map's build) has no test slot**: stage it by its package's README: its two files into
  `CookedPCConsole`, its `Maps=` line into `DefaultMaps.ini`'s `[XComGame.XComMapManager]` list and its `LZArray` line
  into `DefaultLZMutator.ini` (keep each file's CRLF; keep copies of both first and copy them back after, comparing
  hashes); then `--map <its name>`. The map pack aside is not needed for it (EXP-205, F-883).
- **A test-slot map on lab3: move the map pack that shares the slot's name aside first.** lab3's
  `CookedPCConsole\LWRMapPacks\Billys_Fix_Pack_V2` has a record with the test slot's display name (Commercial Alley
  Redux), and Long War looks a map's streamed levels up by display name: with the pack in place a map staged by
  `lab_install.py install` streams that record's levels instead of its own (Commercial Alley's patch levels and a
  fast-rope intro; its own dropship intro is missing). Seen as stray pieces on the map, a Skyranger standing on
  the ground and three thin black rods by the landing (EXP-131, EXP-132, EXP-151). Move the pack's folder out of
  `LWRMapPacks` before the run (onto the same drive, so it is a rename) and put it back after it, whatever
  happens, and check both with a listing.
- DXVK unpacked at `<lab>\dxvk\<version>\x32\d3d9.dll`. The tool puts the DLL beside the game for the run and takes
  it out after, and puts back every config file the run changed.
- The map must be in the lab copy: a game map as it is, or the project's map staged there the way its experiment
  does (the editor's Build and Play in game, or `tools/lab/lab_install.py`).
- No mouse or keyboard in Windows is fine once the stand-in is built. The game asks DirectInput for the system mouse
  as it starts, and with none (the mouse and keyboard switched to another computer, asleep or unplugged) it crashed
  about 3 seconds in (T-45). The tool then puts the stand-in `dinput8.dll` beside the game for the run (a still mouse
  and keyboard where Windows has none; what the game got is in `<out>\input.log`). Build it once with
  `python tools/lab/build_stand_in_input.py --llvm <LLVM bin folder>` (clang-cl, lld-link, llvm-dlltool) into
  `<lab>\bin`. Without it the tool refuses to start with no mouse; then ask the user to connect or wake the mouse.
- A mission of a kind (EXALT's, a UFO, terror, a Council mission, a project's variant) is played from the editor's
  own commands: stage it with Play in game on a test server started with `--dry-play --install "<game>"`, the lab
  copy's folder (it writes everything and starts no game; the `install` setting may name the user's own copy), then
  start with `--game lab3` and `--play-file <game>\XEW\Binaries\XComMapWorkshop-play.txt` (with `--saving` when
  the play staged `XComMapWorkshop-start.txt` too). `--map` opens the map bare: the squad and Sectoid pods, none of
  the mission's commands.
- One hidden game at a time. A run takes about 75 seconds to reach turn 1.

## Starting

```
python -B tools/lab/hidden_game.py --game lab3 --map "<Map>" --squad tools/viewer/tests/squad_default_lwr.txt --out "<lab>/hidden-runs/<name>" --timeout 7000 --step "waitlog 240 m_bTacticalIntroDone" --step "wait 50" --step "key 0x91" --serve 1800
```

(`--game lab` only when the requester asks for LWR 2.x.)

On `lab3` the console is off until a key turns it on (T-54). The example sends `key 0x91`
once **after** the battle has loaded. Do not send it a second time while the console works. Sent earlier it is undone as the
battle loads, and console and `shot` steps are then typed into the game as hotkeys. The `waitlog` above matches an
early line about 12 seconds in; the `wait 50` after it does the real waiting. A loaded save turns it off again
(`LWRSET console off` in the log): send `key 0x91` after every load's wait too, before any console or `shot` step
(EXP-190's were typed as hotkeys and opened the shot view on an alien; F-485).

Run it in the background; it is ready when `<out>\inbox` exists. Always give `--squad`: the game's own squad for this
start cannot walk, and a move order then hangs the game. `--no-aliens` gives an empty map; `--play-file` takes a
commands file of your own instead of `--map`.

A check that needs no back and forth can be one call without `--serve`: the steps, then the game closes.

`--timeout` counts the whole run, start to quit, not the time between commands: 7000 seconds is enough for a full
map's checks, and a run that will take longer is better split into sessions (EXP-114's first session ended by itself
at 3400 partway through).

**A test that saves or loads needs `--saving`** on that command. The game then starts at its main menu, logs in, and
the tool presses the key that opens the battle (the editor's Enable saving, done for you); everything else is the
same. Without it a save never finishes and a load hangs the game.

## Talking to the session

| Want | Command |
| --- | --- |
| Steps, with the log's answer printed | `hidden_game.py send <out> "<step>" "<step>" ...` |
| The active soldier walks to a tile | `hidden_game.py goto <out> <x> <y> [--floor <n>]` |
| The cursor on a tile, steps done there | `hidden_game.py aim <out> <x> <y> [--floor <n>] "<step>" ...` |
| End the game | `hidden_game.py send <out> quit` |

Steps: `wait <s>`, `waitlog <s> <text>`, `console <command>` (several with ` | ` between), `key <name> [count]`,
`shot <name>` (the game's own picture, saved as `<out>\<name>.png`), `type <text>`.

Places are world units; a tile is 96 wide and tile centres sit 96 apart (read real ones first, below).

### Reading the game

- `console getall <Class> <Property>` prints to the log and `send` shows it: `XGUnit Location`,
  `XComTacticalController m_kActiveUnit`, `XGUnit m_bInCover`, `XGUnit m_iCurrentCoverValue`,
  `XGUnit CurrentCoverPointFlags`, `XComLadder Location`, `XComFloorVolume Location`, `XCom3DCursor Location`.
  An array (`m_arrVisibleEnemies`) prints nothing: for line of sight open the shot view (key 1) and read the picture.
- `console ShowCursorLoc` puts the cursor's place, its tile and `PathActionEmpty` at the bottom of every shot.
- The combat log is in the game log (`Combat Log Message`): moves, shots, damage, turns.
- Look at every shot you take (Read the PNG). To photograph a place: `console ViewLocation <x> <y> <z>`, wait 4, shot,
  `console RemoveLookAt`. Never leave a look-at up: it hides the cursor and no path is built, and `aim` then refuses
  a near tile as "too far to point at" (EXP-196: "84 tiles away" for one 19 off; F-749). `RemoveLookAt` alone
  leaves the camera where the look-at put it, and `aim` fails the same way ("61 tiles away" for one 17 off): `key TAB`
  round to the active soldier again (6 with six soldiers) before the next `aim` (EXP-206, F-907).
- `console ToggleFOW` lifts the fog; `key E` / `key Q` turn the camera, `key G` / `key T` pull it back and in.
  A loaded save brings the fog back: toggle it again.
- A camera change among `aim`'s own steps (`SetOverheadCameraParameters`) sends the view away from the cursor: set
  the camera in a later `send`, where the cursor keeps its floor. A building's roofs are drawn only while the cursor
  is on its top storey (`aim ... --floor <top>` first); with it on the ground storey nearby roofs and upper storeys
  are cut, and a narrow lens hides the wall nearest the camera whole. `aim --floor 1` answering at the ground's
  height means that floor tile is open: a probe of what a blast left (EXP-195). Not over a model's wreck swapped in
  by a break: the cursor reads the ground there though soldiers stand on its top; read its floors by a soldier walked
  on or by the save (F-776).
- `console SetCameraYaw <n>` is not a compass yaw: on URB_Bar 295 looked north (+y) and 115 south (EXP-193); on
  URB_TruckStop_EWI 340 looked north-west, the asset view's Game camera, and 160 south-east (EXP-197); on the closing
  test map (a New map) the game's yaw was the editor's camera yaw less 150 (EXP-205). Take one
  shot to learn a map's directions before relying on one. `goto` and `aim` put the play camera's own yaw back: send
  the yaw again after them. `console ShowHUD` does not hide the interface in a `shot` (F-646). A `ViewLocation` camera closer than about 900 to its target
  (`SetOverheadCameraParameters <fov> <distance> <pitch>`) draws the walls near it cut: for a close look keep the
  distance and narrow the fov instead.
- A `ViewLocation` on a game building's wall line, or inside it, cuts that building's walls away (and its roof), at
  any fov: to picture its wall whole, look at a point a few tiles outside the building and narrow the fov (EXP-200).
  A look-at on a line of made walls, between two of them, can leave the wall beside it undrawn: look from a tile or
  two off the line, and check a missing wall in a wider picture before calling it gone (F-861). At yaw 115 on
  URB_TruckStop_EWI the camera stays steep whatever pitch is asked (F-818).

### Playing

- **Move**: `goto`. It answers "stands on" or "did not move". No move means no path: the tile holds a prop, is out of
  reach, or is on another storey than the one picked. After a move the game goes on to the next soldier only when he
  has no move left (then he is out of Tab's round until the next turn); a short move keeps him active, and a
  `TeleportToCursor` meant for the next one moves him: read `m_kActiveUnit` first (F-899).
- **Which way he went**: the combat log's "moved N tiles" (which `goto` prints) is Long War's straight distance from
  where the move started to where it ended, not the path: a walk round a wall reads the same as one straight across
  it (F-272). To see the path, `console DebugPaths original 1 | DebugPaths final 1` draws the tile path (green) and
  the line walked; `aim` at the destination and take a shot before ordering the move. A move is over in a second or
  two, too fast for shots or readbacks during it, slomo or not (EXP-122 tried 0.05 to 0.25, set before the click: a
  slomo sent in the same moment as the click loses the click). Take the path's shot from `aim`'s own camera: a camera
  change among its steps moves the cursor, and the path drawn is then to another place (F-492). `aim`'s camera comes
  as close as the target is near: for a destination a tile or two off the picture shows little of the path, so aim at
  one a few tiles past the obstacle (F-749).
- **Order a move only by `goto`, or by the right-click inside `aim`'s own steps.** `aim` puts the camera back when it
  ends, so a click sent afterwards in a `send` of its own lands on another tile: in EXP-122 four soldiers went 15 to 18
  tiles the wrong way and woke pods.
- **Which ladder he climbed**: "moved N tiles" for a climb grows with its height (on LWR 2.x: 1 storey 1, 2 storeys
  1, 3 storeys 2, 5 storeys 3, 6 storeys 4, 10 storeys 6). Order a soldier up the map's own ladder of the same height
  and compare: a way round by another ladder reads more. Going down, the game's drops reach 10 storeys, so only a
  climb down from higher than that rules out a drop by height alone. A soldier left on a ladder's top tile blocks
  the next climb there. To identify a shorter descent, compare new `XGAction_ClimbLadder` instances with their
  `m_kLadder` and `m_bAscending` during the move. Check `XGAction_DropDown` as well.
  If a short move finishes before the query, use the unclear check's retry. Aim first. Read
  `getall WorldInfo TimeDilation`, set `WorldInfo TimeDilation 0.15` with the console's `set`
  command, send the press and release separately and query the action immediately. Restore
  the recorded value in a cleanup step even if the read fails, before saving or leaving the
  battle. This caught a one-storey climb in a Wildfire test. If the action remains unidentified,
  report the destination reached and leave the method of traversal unclear.
- **Storeys**: `--floor 0` is the ground and the inside of a building (its roof is cut away for the pick); roofs and
  upper storeys need a higher one, and the game takes the ladder or stairs by itself. Read the height `aim` reports
  to see which storey a number is on that map. Aim at an upper storey from within about ten tiles. The count stops at
  the map's highest (URB_Bar: 3, `m_iMaxFloor`): there it picks whatever is highest under the cursor, a roof or a
  platform 640 up alike. A `--floor` stays for later aims that give none: after an upper floor's, give `--floor 0`
  on every aim (EXP-191's next teleport landed on a truck's roof; F-492).
  For distant decks `aim` and `goto` raise the camera and centre the mouse ray by the HUD hit (EXP-208, F-993).
  Check the cursor z on each storey. For a doubtful pick add `"console getall XComHUD CachedHitLocation"` to
  `aim`'s steps. The cutdown alone can vary at the same ground hit (F-994). For dark cutaways, compare
  `viewmode unlit` shots and restore `viewmode lit`.
- **Put a soldier somewhere at once**: `aim <out> <x> <y> "console TeleportToCursor"`, then `key TAB` round to him
  again (his paths are stale until he is reselected). A teleport that reveals a pod leaves the camera on the pod,
  and the next `goto` or `aim` fails ("The cursor lands on ..."): `key TAB` round to him once more to bring the
  camera back (F-485). Without that `key TAB` the camera stays where he was: the next `aim` runs away ("70 tiles
  away, too far to point at") and its pictures show the old place (F-765). A teleport onto a tile the game won't
  take does nothing, with no log line, or moves him to a neighbour (`Debugged invalid location`): read his place
  after each one (F-492).
- **Aliens**: `aim <out> <x> <y> "console DropSectoid"` (also DropMuton, DropThinMan, DropFloater and the rest of
  the cheat manager's Drop list). `console ToggleInvincibility` and `console killaliens 1` exist too.
- **UFO commander placement** on LWR 3.00.01 ([EXP-246](../../../research/experiments/EXP-246-ufo-commander.md)).
  Ordinary Play in game has no commander. In a private copy of the UFO mission's play file, keep the
  Sectoid profile and add this line before `open` to include two Outsiders in a command pod.

  ```text
  set XGBattleDesc m_kAlienSquad (arrPods=((eType=ePodType_Commander,eMain=eChar_Outsider,eSupport1=eChar_Outsider)))
  ```

  Check for five pods. Before moving, match `getall XGPod m_kSpawnInfo` to `getall XComAlienPod bCommanderPod`
  and `getall XComAlienPod Location`. Read the actual pawns with `getall XComOutsider Location` in the
  persistent level. Ignore the archetype. Compare all logged search origins, the final point and
  `LWRROOF` with the ship. A global object query can also see volumes removed from the level.
- **Shoot**: `key 1` (the shot view), `shot`, `key RETURN`.
- **Grenade**: its ability key (see the bar in a shot), then, while the view is open, set the camera by hand so the
  aim falls on the target: `console SetOverheadCameraParameters <fov> 1256 -89 | SetCameraYaw <yaw>` with the values
  of `hidden_game.aim_camera(thrower, target)`; shot to see "Targets"; `key RETURN`, and once more if a box asks
  about a friendly unit. Put the camera back: `console SetOverheadCameraParameters 70 1256 -45`.
- **Rocket**: the heavy's rocket ability key, then the camera as for a grenade, a shot, `key RETURN` (twice if a box
  asks). On LWR v3 the default squad's heavy has no rocket: start with
  `tools/viewer/tests/squad_lwr3_rocket.txt` (her `eItem_ExaltRocketLauncher` and `ePerk_FireRocket`). Aimed at a
  storey above the shooter, the aim falls first on the shooter's own storey: `console Mouse_Scroll_Up` in the
  rocket's view raises it (EXP-120). The rocket's cooldown allows one a battle: a second rocket test is a fresh
  start of the map.
- **Hack an array** (covert extraction, data recovery; any actor a click uses): it is no ability on the bar. Select
  the operative, `aim <out> <x> <y> --floor 0 "console TeleportToCursor"` beside the array and `key TAB` round to him
  again; set the camera with `hidden_game.aim_camera(operative, a point 1.5 tiles past the array)` as for a grenade;
  `console Left_Mouse_Button_Press`, then `console Left_Mouse_Button_Release`; put the camera back. The log says "Hack
  in progress", the result comes at the next XCOM turn ("Data Acquired" or "No Data Found"), and the operative is out
  of Tab's round meanwhile. `aim`'s own click usually picks the tile beside the array instead (EXP-123).
- **A hold area** (data recovery): EXALT takes it by standing in it with no XCOM unit there; a soldier in it
  blocks the hack. Walk units in and out with `goto`: one put there by TeleportToCursor does not change its count
  (EXP-55). `console DropSectoid` inside it starts a hack at the next alien turn.
- **Waves that come late**: an EXALT level's wave sets (an array's reinforcements) come on the script's turns and a roll
  on the aliens left; `console killaliens 1` before ending the turn brings them sooner (EXP-123).
- **A stage's points** (an EXALT level's wave set, the EXALT view's list): check them by the stage's first wave. Each
  unit lands on one of the stage's points, one a point, so `getall XGUnit Location` after the wave tells whether the
  new units stand on the project's points and nowhere else. Under Long War a covert extraction's sets come on its
  clock, not on the arrays' events: Wave 1 (set 5, array 4's) from the end of turn 6 on Classic (difficulty 1, the hidden runs'), each later wave three
  turns after the one before (F-340).
- **A blast with no soldier**: `aim <out> <x> <y> [--floor <n>] "console ExplodeIt <radius> <damage> <world damage>"`
  bursts at the cursor with a projectile as its causer (a fracturing piece counts the world damage: 35 is a rocket's
  or a grenade's on Long War, 1000 breaks any toughness), and strikes no piece directly.
  - The cursor moves with the camera: after a `ViewLocation` (or any camera change) in a later `send`, the cursor is
    no longer on the aimed tile and the burst goes off elsewhere. To photograph a burst, put both in one console
    line inside `aim`'s own steps: `"console ExplodeIt ... | ViewLocation <x> <y> <z>"`. A `shot` in that same line
    is written before the camera moves (it shows `aim`'s view): take it as `"wait 1" "shot <name>"` after (F-777).
  - `aim` says "too far to point at" beyond about 20 tiles from the active soldier: `TeleportToCursor` him partway
    first. It also fails with "The cursor lands on (x-96, y), not on (x, y)" for some tiles, and for far ones while
    the soldier is far: take the neighbouring tile, or bring him closer (F-629).
  - Under Long War `ExplodeIt` counts a unit's damage from the projectile's start, which halves it (50 to 25); a
    piece's own blast (a car's, a breaking model's `RadialDamage`) hits units at its full damage (EXP-194).
  - Each step costs 2 to 3 seconds, so a `shot` after the blast's line comes 3 s or more after it: too late for
    debris or sparks; `slomo` did not help. A `shot` put into the blast's own console line (`... | shot`) is taken in
    that frame but stays as the game's `ScreenShotNNNNN.bmp` in `XComGame\Screenshots\PCConsole` (collect and delete
    it yourself). For a sound that plays once, put `console ListWaves` as the step right after the blast (F-629).
  - That frame is the only early one: the next step's picture is 5.5 s on, `slomo` changes nothing and `key F9` writes
    no picture. To slow the game itself use `console set WorldInfo TimeDilation 0.05` in the step before the blast
    (Long War holds it at 1.333333, so `slomo` is undone; put that value back after): the game's pictures then fall
    about 0.14 s of game time apart. Sounds still run in real time, and `ListWaves` in the blast's own line is too
    early; `getall AudioComponent SoundCue` names no one-shot debris cue (F-764). aim's camera has the cursor at the picture's top-left corner: to frame a case, put the soldier on its
    far side or on its top (`aim ... --floor 1 "console TeleportToCursor"`) and blast from about three tiles off.
    In slowed time a `ViewLocation` in the blast's line glides at the slowed speed (the pictures show the camera on
    its way), and one set before the blast moves the cursor: only `aim`'s own frame is still, and it shows the side of
    the tile toward the soldier (F-862).
  - A fracturing wall's fragments: `console obj dump XComDecoFracLevelActor_<n>` prints `ChunkHealth(i)` for each
    (the count, and at or below 0 what broke); `getall XComFracDecoComponent m_DecoFracParent` names the walls that
    have chunks (F-859).
  - Whether a break played its effects and sounds: `getall XComDestructibleActor_Action_PlayEffectCue bActivated` (and
    `..._PlaySoundCue`) and the emitter pool's `getall ParticleSystemComponent Template` afterwards; a `getall` in the
    blast's own line sees none of them yet (F-728).
  - Negative numbers need no `--`: `aim -- -135 527 ...` loses the steps without a word.
- **A made floor in a picture**: take it by `aim` (the camera straight down on a soldier) beside a picture taken the
  same way before the hit; with `ViewLocation` the cutaway can hide a made floor even when it is whole (EXP-120).
- **Next soldier**: `key TAB`. **End the turn**: `console EndTurn`, then wait about 25 seconds. A soldier out of
  moves (after a dash or a grenade) leaves Tab's round, so `key TAB 6` lands on someone else and a `goto` then walks
  him: read `getall XComTacticalController m_kActiveUnit` and press TAB one at a time.
  A missing reply and an explicit `m_kActiveUnit = None` need different checks. If there are
  no replies at all on lab3, check for a console reset before typing more commands. If the
  console answers but no soldier is selected, take a shot. When soldiers are still in the
  evacuation area, a prompt to abort the mission can hold the turn open. On that prompt
  use `key ESCAPE` to continue, wait for the next XCOM turn and read the active unit again.
  In a Wildfire test this recovered the original soldier without a restart.
- **From above**: with `SetOverheadCameraParameters <fov> 1256 -89 | SetCameraYaw 295` on URB_Bar +Y is up and +X is
  LEFT in the picture (Unreal's left-handed world). Put a soldier on a known tile in the picture to be sure.
- **Tiles from a quicksave.** The session restores the lab's saves on exit. For tile evidence,
  wait for F10 to finish, verify that the new file belongs to this battle and copy only that
  save into the private out folder before another save or exit. Use distinct names before
  and after reload. `python -B tools/lab/save_tiles.py <save> <map.upk> --tiles <x0> <x1> <y0> <y1> <z>`
  compares the game's tiles with the built map.
  Use `python -B tools/lab/save_tiles.py <save> <map.upk> --links <x> <y> <z>` for outgoing links.
  Repeat `--links` for the other end. Match each destination, the two points and the reference pair
  in that save. Check for `ClimbLadder Landing` versus `DropDown Landing`. Saved links prove available
  routes. Only a live action or animation identifies which route a soldier took.
- Menus go by the arrow keys and Enter, `key ESCAPE` backs out.
- **Save** (a `--saving` session): `key F10` is the quicksave; wait 8. **Load**: `key ESCAPE` (the pause menu),
  `key DOWN 2`, `key RETURN` (Load Game: the newest save of the tab it opens on is first and selected; take a shot
  to be sure), `key RETURN`, `key RETURN` again for the box that asks, then wait 60 for the map. The list can open on
  another game's tab (on lab3, an old Ironman game's): the tabs at its top are the profile's games, `key Q` and
  `key E` move between them, and the run's save is the `QUICKSAVE` dated now; change tabs until the shot shows it
  (F-485). With the interface hidden (`UIToggleVisibility`) the pause menu and the list are hidden too: send
  `console UIToggleVisibility` before the load's keys (F-883). After the load, `key 0x91` on lab3 (above), then read the units again; a `shot` sent before it is typed
  as keys and lost, so a load's first seconds can't be pictured. If console lines after it still go in as keys (an
  ability's view opens, the camera stays), the console is off: `key ESCAPE`, `key 0x91` again (F-818); sent while the console works, that `key ESCAPE` opens
  the pause menu, and one more closes it (EXP-200). The run's saves and the profile are put back when
  the session ends, so no save outlives it.
- If `send` stops with a `charmap` error, a log line held a character the console's code page lacks: run the tool
  with `PYTHONIOENCODING=utf-8`.
- A map's pods may stand where its notes did not expect, and aliens scamper onto and against placed models: read
  `getall XGUnit Location` first, and kill those by the checks with `ExplodeIt 32..170 50 0` on their tiles (world
  damage 0 breaks nothing), keeping one pod alive and far away so the mission goes on. Far from every car too: a car
  blown at a turn's change killed the last alien beside it and ended EXP-198's mission.
- A move ordered onto a tile with a prop ends on a tile beside it: `goto` then says where he is.

### Sounds

- `hidden_game.py listen <out> <x> <y> <z> [--distance <d>]` puts the camera `<d>` world units from that place and
  prints what the game is playing there: volume, wave, the actor it belongs to (the console's `ListWaves`).
- **The game hears from the camera, not from the place it looks at.** The play camera stands 1256 from its target,
  farther than most ambient sounds reach, so "is it heard here" is asked with a `--distance` a player's zoom would
  give, or one inside the sound's reach to prove it plays at all.
- A sound's reach and wave: `console getall SoundNodeAmbient RadiusMin | getall SoundNodeAmbient RadiusMax | getall
  SoundNodeAmbient SoundSlots`; its place: `getall AmbientSoundSimple Location`. Full volume inside RadiusMin, none
  beyond RadiusMax; a full ambient sound lists at 0.60.
- A sound that plays once (a shot, a voice) is in the list only while it sounds: ask right after what causes it.
- The run is silent: the tool mutes the game in Windows' mixer while it runs and unmutes it at the end, and the
  list is not touched by that. If a run was ended from outside (a timeout, a killed process) the game may stay muted
  for the user's own next play: say so in the report; the next run that ends by itself takes the mute off.
- This is the engine's own list, not a recording: it says a sound plays and how loud, not how it sounds.

## When the game crashes

A run that ends by itself (exit code -1073741819, an access violation) with nothing in `Launch.log` crashed on a
thread of the game's own. Run it again with `--crash-log`: the stand-in DLL then logs the fault to `<out>\input.log`
(module and offset, what it touched, registers, the module addresses on that thread's stack) and the run prints it.
DXVK's settings for every run are in `<out>\dxvk.conf`; its texture budget is off because loads of battles with
aliens crashed with it (T-46).

## What it cannot do

- No real mouse: no clicking on the interface, no dragging. Controller mode stops the game at a reconnect box.
- Without `--saving` the battle cannot be saved or loaded.
- This workflow uses an LWR test squad. Plain Enemy Within needs separate squad and setup verification.

## Afterwards

- The pictures stay in the out folder under `<lab>`; a note or a finding says in words what a picture showed (copy
  one to `private/shots/` only when the check's record needs it). Nothing from a run is committed.
- A finding goes into the findings register, a tool change into the change ledger, as for any check.
- End a session with `send <out> quit`, not by killing it, so the game's sound is unmuted again.
- Check the lab process by executable path. Verify that the lab copy's configuration, saves, staged
  packages, map packs and temporary DLLs match their pre-run state. Leave any other game alone.
