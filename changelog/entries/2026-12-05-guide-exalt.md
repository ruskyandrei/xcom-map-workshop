### The guide's EXALT pages: the EXALT view, a mission's own landing and the Missions window, with pictures

The EXALT missions work in [guide.html](../../tools/release/guide/guide.html), checked against the editor on a test
server and given its pictures:

- **The EXALT view** gains two pictures with legends. [exalt.webp](../../tools/release/guide/shots/exalt.webp): the
  Police Station's data recovery, the hold area it opens second picked in the car park (its box in its tint, a white
  handle, its floor tiles filled, the transmitter it holds, a reinforcement point; the panel's Turns to capture, Order,
  As the map has it and About). [exalt-arrays.webp](../../tools/release/guide/shots/exalt-arrays.webp): the Liquor
  Store's covert extraction, a radar array picked beside one of the points it calls, the Views list kept open on the
  wave sets (the panel's Array, Select its points, Copy and Delete, and its reinforcements in words; the legend says
  the title counts the level's arrays in their own order). The text now says that a data recovery keeps its two hold
  areas (moved, sized and ordered, not copied or deleted), that a data recovery has radar arrays too (copied and
  deleted, all sending one event no wave set answers), where the Add panel's Radar array is (Kind: Spawn points), that
  a deleted array is drawn pale with Restore and a covert extraction warns below two, how the wave sets count their
  points, and that the evac has no arrows, the Build moving its marker, icon and trigger volumes with the landing.
- **A mission's own landing** (Landing zones) gains
  [exalt-landing.webp](../../tools/release/guide/shots/exalt-landing.webp): the data recovery's own landing moved
  along the street and picked in the normal view, its M badge, the evac's marker in its middle, the map's zone 3 beside
  it, and its panel (Copy greyed, As the level has it). The text adds where it is picked, no Land here, and the map's
  zones numbered without it.
- **Missions**: the intro names the data recovery and covert extraction among the kinds a map can be given; a map
  that hasn't one can be given either, its parts from the Police Station's or the Research Outpost's level, placed in
  the EXALT view. [missions.webp](../../tools/release/guide/shots/missions.webp) is retaken (the window now lists the
  two kinds): a covert extraction added to the Bar with its short row and chip, 2 of 6 placed, beside Terror.
- **Elsewhere**: the Spawns view's opening no longer lists capture points and radar arrays (they are the EXALT
  view's); "capture points" read "hold areas" in What a mission adds, the kinds of pieces table and the Mirror table
  (where a mission's object is no longer said to be left uncopied); the keys table has Shift+T.
- **What it can't do yet** (Missions and gameplay): a mission's own objects are moved and not copied or deleted, but a
  radar array is copied and deleted too; new items for the two hold areas (no third), an added data recovery's or
  covert extraction's intro flying to the map's own landing (place its landing by it), and the evac following the
  landing (its trigger volume never sized by hand); No mission scripting names the EXALT view's parts and values.

[take_shots.py](../../tools/release/guide/take_shots.py) has two new shots, `exalt` (which also takes
`exalt-landing`) and `exalt-arrays`, last in its order as they open other maps, and `missions` adds a covert
extraction to the demo project and places its landing and an array before the picture, undoing them after. No other
picture was replaced.

Two bugs met on the way are in [KNOWN-BUGS.md](../../KNOWN-BUGS.md), not fixed: KB-57 (the Police Station's first
hold area fills none of its floor tiles: the room's floor is drawn over their saved height, so the picture uses the
second hold area) and KB-58 (Ctrl+D and Delete on one picked mission object say nothing; Ctrl+C's hint doubles its
words).

Checked: every shot taken in one run on a test server, the Missions window's undone covert extraction leaving the
shots after it as they were; the run stopped once at the diagonal cover shot (the farm map's page reloaded under its
Shift+C), so that shot and the two EXALT ones were taken again on a fresh server, the diagonal one passing. The new
and retaken pictures looked at; `guide_tools.py compare` and `look` on the changed sections; the viewer suite's guide
tests, the release, repo and node suites. Other pictures differ from the guide's for earlier work (the tool strip's
Size button, the Normal view's Landing zones switch, among them the Views list's): they wait for a general pass.

The last release's zip still has the earlier guide, and the guide page republishes only when main is pushed.
