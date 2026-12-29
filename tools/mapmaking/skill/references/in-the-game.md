# In the game: what only the game can tell, marked views and reporting

Read this before asking the user to play a map or test a prefab, while preparing the pictures and the short
checklist they will use, and when you write down what was seen. The workspace's tools never start the game: the user
presses **Play in game** for a map or **Test in game** in the prefab builder, plays, and tells you what they saw. Your
part is to check everything you can offline first, ask the game only what it alone can answer, make each question
easy to answer, and record the answers honestly.

In the editor's Settings, **Remember Snap and view settings** keeps Snap, Look, Scene, the 3D
resolution limit and Normal view switches in that browser. If the editor reopens with lights,
floor boxes or effect markers visible, check **Normal** in the **Views** list. These preferences do not change
the project or mapmaker's pictures. **Enable saving by default** is separate. Check the Play
options with the user. A mission that requires saving keeps it on.

The installed editor ships `map-making` and the optional `map-review`. The repository's separate `game-test` skill needs a
dedicated lab copy of the game. Never count an offline validation as a battle or start the game for the user.

## Offline first, then only what is left

- **Check offline everything a build can tell:** the compile, floors and links, cover, routes, shapes, size. Ask the
  game only for what those cannot tell, and say in the checklist what the play adds over the offline checks.
- **Never present an offline estimate as a game result.** A scratch result, a project saved to the user's editor and
  a map actually played are three separate claims. A reachability count, a cover map or a rendered picture says what
  the rules predict, not what the game did.
- **Test early.** Have the bare structure (walls, floors, stairs, landings) played on a quick build while the
  furnishing is still being written; a grid that is too tall or a landing with no starting floor shows at once, before
  hours of dressing depend on it.
- **One landing per question.** Long War lands at any of the project's zones and plain Enemy Within at the map's own
  landings. A test that needs the squad at one place is built with that zone alone, or the checklist says how to
  tell which zone was used.

## What only the game can tell

- **The landing:** where the squad actually stands, the intro flight, whether the Skyranger stays or leaves and is
  heard.
- **The cursor and the cutaway.** A still picture does not show what a moving mouse does: floors that flicker under
  the cursor, a storey that vanishes when the mouse crosses to another wing, light that stops at a patch's edge. A
  roof or storey is drawn only while the cursor is on it. Ask for the cursor put inside and outside each building
  part, on bridges and stair houses, with the battle camera at two different turns.
- **Movement over stairs, ladders and roofs.** An order to a tile more than one move away by the stairs can end on
  the soldier's own storey above or below it, so test stairs over short routes (a flight a move). A climb down a
  ladder can't be told from a drop: ask about ladders as routes up.
- **Cover readings:** one reading per kind of scenery not read in the game before (the cover shield next to a
  soldier), not every tile.
- **Destruction:** a breakable group going together (the piece and its block), a made wall's posts staying.
- **Light, fog and colour:** a baked build's look, the fog (set only when the level loads), lamps on made floors,
  whether the sun shades soldiers, and how dark a night map really is.
- **Sound:** the background bed, placed sounds heard from the battle camera, fires crackling, and that nothing of the
  base is heard or said that does not belong (no gulls over a snow town, no voice line about a shark that is gone).
- **Moving effects:** animated water, falling snow over cut-away rooms, smoke and fire placement.
- **Fog of war:** snow drifts and clumps that stay bright in explored fog (see
  [pieces](pieces.md#what-a-piece-does-in-battle)): have a soldier stand beside them and then twenty tiles away, and
  compare. Use ground the squad has explored for this check.
- **UFOs in LWR.** Before moving on turn one, look at the distant ship with fog on.
  Scroll up to see the roof. The lowest floor can show just a faint outline.
  In LWR 3.00.02 check `LWRUFOFOG` in the battle log. If it reports `no UFO volume`,
  check the built UFO flag. For `no roof column found`, compare the fallback viewer
  height with the [ship's roof](missions.md#the-mission-list). A count of active
  viewers alone cannot tell you whether the hull shows through the fog.
- **Made roofs and impacts:** that a made roof is drawn at all, and that a pod's impact (pod, vapour, marks) hides
  with its roof.
- **Mission behaviour:** EXALT objectives and the data recovery handoff (an operative in the first area, the blocked
  hack, walking out, the counter, the second area reached by the fallback route, both wave sets), and what EXALT
  missions remove.
- **Ground looks:** a ground look judged in the editor can come out flat and smooth in the game.

## Marked views

- **Prepare a marked picture for each item:** `mapmaker shots marked <key>` draws numbered markers at the places to
  look, from the camera the player will use, with a legend (`mapmaker shots prefab <prefab>` pictures a prefab). One
  picture per item, and the checklist names the marker numbers.
- **Check the camera behind each marker before sending.** A capture taken while a large lit map was still loading
  showed the previous camera behind the new markers. The picture must come from the finished, lit page of the build
  being tested.
- **The project's opening view is stored in the editor's axes:** camera and target as `[worldX, worldZ, worldY]`. A
  game position and a stored view use different orders; convert before marking.
- **Ladders are marked as routes up only.**
- **Night maps:** add the same pictures in the Neutral look; the Game look is too dark to read shapes.
- **Prefab tests** stand the prefab on a blank stage with its ground at world z 0 and its corner at the test's
  translation: mark places in the stage's coordinates (see [prefabs](prefabs.md#testing-a-prefab)).

## The checklist for the player

Keep it short, specific and in the order the player will meet things. Each line names a marker, what to do and what
to look for. For example:

1. Start the battle with **Play in game**. Does the squad land at marker 1, facing the yard?
2. Move a soldier into the workshop through the door at marker 2, then up the stairs at marker 3 (one flight a move).
   Do the roof and the upper floor cut away over him? Move the cursor outside and back.
3. Climb the ladder at marker 4 to the roof. Can he stand on the roof tiles beside the AC unit?
4. Put a soldier beside the crate stack at marker 5: half or full cover? Shoot it: does the cover go with it?
5. From the landing, look toward marker 6 for a minute: is the lighting and fog as in the picture? What is heard?
6. If a floor seems missing (marker 7): raise the cursor to its height, turn the camera twice, and move a soldier
   onto it and across before calling it missing. After a roof climb, selecting the soldier can leave the cursor a
   floor down.

Ask for **Enable saving** to be ticked in the play window, above all on a cleared EXALT base, where a battle played
without it once hung in a save that never ended. Add only items that apply: water (two frames a few seconds apart
from a fixed camera at a bend, looking for moving ripples and distortion over the bed, seams, flow across dry banks,
flicker at crossings), snow glow, EXALT steps, impacts.

## When the player reports something odd

- **Read the game's log before blaming the map.** It is `Launch.log` in `Documents\My Games\XCOM - Enemy
  Within\XComGame\Logs` (in `<game>\XEW\XComGame\Logs` for an install started with `-nohomedir`), and the game
  starts a new one each launch, so read it before the next play. Look for the map's play name, the streamed
  levels, the landing lines, the command line the game was started with, and errors.
- **A unit somewhere it should not be** is traced in that log. Under Long War, each alien move's start tile is in the
  `Testing base tile ...` line before its `LWRMOVE` line (tile numbers count from the built map's corner);
  `LWRDOOR` names each door it passed unseen; `LWRWARP bad tile` marks a move begun in a tile the game counts as
  taken. Drones glide straight through a wall or window where their path has a door or window step: that is Long
  War's, and happens on the game's maps too. A soldier's `LWRFALL ... DROPPED` is Long War's reaction-fire freeze.
  `Debugged invalid location for` a soldier after a move from a stair means the stair's tile floors sit off the level
  (see [buildings](buildings.md#stairs)).
- **Spawn problems:** Long War's spawn picker logs `walk test target`, `no walking route` and `walk test switched
  off`; read them before changing a landing (see [missions](missions.md#landing-zones)). A data recovery's attacking
  hacker's path is in `LWRPATHSTEP` lines.
- **A screen recording** is read as frames (for example `ffmpeg -i <file> -vf fps=2 frames/f%03d.jpg`, where
  ffmpeg is installed); the difference of two frames a moment apart shows what flickers.
- **Read the workspace test server's log** after the user has worked on a project there: page errors in it can point
  at a fault they did not mention.

## Recording what was seen

- **Keep three lists:** seen in the game (by whom, which build and revision, what exactly), checked offline only (by
  which check), and not checked. A thing not seen in the game is said so; "not reported" is not "fine".
- **Name the build played:** a quick build is lit wrongly and a later build may differ; tie each answer to the build
  attempt and the project's revision it came from (`mapmaker runs <key>` names each attempt's run, mode and
  revision, and marks the one of the save as it is now). If the project changed since, mark the answer stale.
- **Name the game:** Long War Rebalance (which version) or plain Enemy Within; landings and spawns differ.
- **Turn what was learnt into a lesson:** a fact of the game, a trap or a check worth running goes into the
  workspace's `LESSONS.md` with the check that would have caught it.
- See [checklist.md](checklist.md) for the full set of passes before a map is called done, and
  [the skill](../SKILL.md) for the report's shape.
