### The guide's Skyranger and a mission's landing as a tick on a zone, with three pictures

The map's one Skyranger (the Skyranger place plan's stage 1) and a mission's landing ticked on a landing zone (its E1
to E6) in [guide.html](../../tools/release/guide/guide.html), checked against the editor
([skyranger_wiring.js](../../tools/viewer/web/skyranger_wiring.js), [zones_wiring.js](../../tools/viewer/web/zones_wiring.js),
the Skyranger and landing zone panels in [index.html](../../tools/viewer/web/index.html),
[skyranger_edits.py](../../tools/editor/skyranger_edits.py), [stream_edits.py](../../tools/editor/stream_edits.py),
[mission_edits.py](../../tools/editor/mission_edits.py)) on a test server:

- **The Skyranger**, a new part of Clear map and landing zones (`#skyranger`, after Landing zones): what it is, where
  it is drawn (the Landing zones view and the normal view's Landing zones switch), beside zone 1 until moved; picked
  with a click and moved and turned by its gizmo as the Snap setting says (any angle with snap off, 15 degrees, quarter
  turns), `[` and `]`, Mirror's facing, one undo step each; one per map (copy, cut, Ctrl+D and Delete say so, Shift on
  an arrow moves it); leaving after the landing by default, the Build taking the map's grounded Skyrangers out under
  plain EW as under Long War; Stays on the map (plain EW keeps the grounded one there; under Long War the intro's ship
  stays until a save is loaded), with its warnings for pieces and reachable floor tiles; the eight flights and flight
  05's hover; the notes while it leaves; its shadow in a baked build.
- **A soldier left in the air** (F-352, EXP-130): the landing zones' warnings bullet says that after the landing the
  game puts each soldier on their soldier tile, and where a piece they can't stand on is there, that soldier is left
  in the air where the intro's Skyranger landed (on a car's roof they stand on top), and that the Build warns of it
  (`landing-blocked`). It is said of a zone's soldier tiles, kept or hidden Skyranger alike, not as a Skyranger limit:
  the earlier draft's sentence that a kept Skyranger under Long War can leave a soldier in its cabin is gone.
- **Where a mission lands** (`#level-landing`, rewritten for the tick): a zone's panel has a tick "<mission> lands
  here" for each data recovery or covert extraction the project serves; ticked, the Build lays that mission's landing
  out at the zone, its evac with it; a mission lands at one zone, so a tick on another moves it; only a normal or
  inside zone takes one; every zone numbered, with an M where missions land. With no zone ticked, a kept mission's
  landing is drawn where its level has it (while the header shows the mission) with an M in place of a number, picked
  by its badge, its panel with no Long War or Plain EW tick, no copy and no delete; moved or turned it becomes a zone of
  its own ticked for the mission, Long War off, and that zone deleted puts it back. An added mission's Place ticks the
  zone that holds the map's landing 1.
- **The eight-tile note, back in its new form** (`landing-exalt-intro`): an added data recovery or covert extraction
  ticked on a zone more than eight tiles from the Skyranger (the place set by hand, else beside zone 1) gets a note in
  the zone's panel and in the Build's notes, said at the end of `#level-landing` and in the EXALT limits' bullet on an
  added mission's intro.
- **Other sentences the Skyranger and the tick made untrue**: a zone's drag no longer says the Skyranger always
  follows and only its shadow shows under Long War (it follows zone 1 until placed by hand); the Landing zones view
  picks a zone or the Skyranger (its bullet, the Views list, the keys table); the EXALT view's opening says the mission
  lands at a zone ticked for it; the EXALT view's bullet on an added mission says Place ticks the zone of the map's
  landing 1 and picks it; the limit on a moved landing leaving the grounded Skyranger's dust on plain EW is gone (the
  dust moves with the ship, and the Build takes both out unless it stays).
- **A new picture**, [skyranger.webp](../../tools/release/guide/shots/skyranger.webp): the Bar's Skyranger picked on
  the street beside zone 1 in the Landing zones view, with its gizmo, flight 03's path in dashed over the car park, and
  its panel (Beside zone 1 and Put back, what the game does, Flight and its line, Stays on the map, the note on the
  wall it stands in); eight marks, the legend under it.
- **A retaken picture**, [exalt-landing.webp](../../tools/release/guide/shots/exalt-landing.webp): the Police Station's
  data recovery's landing moved along the street, now landing zone 6 with an M beside its number, picked in the normal
  view; the map's zone 3 beside it with its number alone, the evac's marker in its middle, and its panel (Used by with
  Long War off, Data recovery lands here ticked, Delete). Its alt, caption and seven-item legend rewritten. The EXALT
  view's picture (exalt), taken in the same run, matched the guide's and was kept.
- **A retaken picture**, [exalt-list.webp](../../tools/release/guide/shots/exalt-list.webp): the EXALT list on the Bar
  with a data recovery added, its Landing row now naming the zone its Place ticked (Landing zone 1) where it read
  "placed", and its first stage's units as the list now gives them (2 units each). Its alt and caption say the landing
  is ticked on landing zone 1, and legend item 2 that the Landing row names the zone, which a click picks.
- **take_shots.py** ([take_shots.py](../../tools/release/guide/take_shots.py)): the shot `skyranger` (after
  `landing-zones`), with `placed()` (a point in the ship's own frame), `path_point()` (a point of a flight's path from
  [dropship_flights.json](../../tools/viewer/dropship_flights.json)) and `scene()` (the Scene and Floors buttons set
  and put back: the shot shows the map Full, as the Skyranger stands outside the play area); it makes no edit.
  `exalt_landing` writes the zone the landing's first move makes (ticked for the level, Long War off), checks its
  panel's tick, and marks the zone's number and its M in a dashed box (their places from the zone's badges and the
  camera's right), the map's zone 3, the evac, the Used by and tick rows and Delete; it no longer waits for "Moved
  from where" or numbers the zones without a mission. `exalt_list` checks that the Landing row names Landing zone 1
  after its Place, and its docstring says so.

Checked: the shots taken on a test server with scratch projects, builds and logs, and looked at (skyranger,
exalt-landing twice: the second with the dashed box, and exalt-list twice: the second with its new check); exalt and
exalt-list compared with `guide_tools.py compare` and `sheet` (exalt the same, exalt-list changed in its Landing row
and its first stage's units); `run_tests.py viewer -k guide` and `run_tests.py repo` pass; `guide_tools.py look` on
`#skyranger`, `#level-landing`, its figure, `#exalt` and the EXALT list's figure read. The last release's zip still has
the earlier guide.

Known gap: `exalt_list`'s second reinforcement point lands from run to run on the street behind the Bar's sign or on
the pavement by its pole (the click at the floor tile's place); the picture kept has it behind the sign, as before.
