### The Patches view in the user guide, the README and the editor's records; Clear map's part named plainly in it

Part F of the patch levels plan, the words and records (the closing game run's note and findings are written apart).

- **The user guide** ([guide.html](../../tools/release/guide/guide.html)) has a section of its own, *The Patches view:
  Long War's patch levels* (`#patches`), with five numbered pictures: what a patch level is and where the view is (the
  Views list, Shift+P, shown only while the header's mission streams a Long War patch level, so on Long War Rebalance
  only), its list (levels, parts counted, the script's changes as sentences, the working lights' line, a level whose
  script is read as one, the Firaxis levels at the foot), a change picked (its targets outlined, its panel, the targets
  no rework area holds), a hidden cover block picked (the pieces' gizmo, what it adds over the map, what is refused
  and why, a part moved being the project's), a rework area picked (its arrows, its white reach handle, Reach, Delete
  and Reset, what an area does in the battle, the warning when a kept block is left in no area, the diagonal cover
  marks), and a level, its script or a change off (the ticks, All on and All off as Clear map's part, On and Off,
  Delete on a change, the changes that go off with a deleted part or area and why, every edit made in the variant's
  own copy of the level). Elsewhere: the contents; *What it does*; the window's and the header's legends; the Views
  list's picture retaken with its Patches row (legend 9, Map grid now 10) and the views with a list under their row;
  Ctrl and the wheel in the view; the same controls on a patch part and a change; the chips table (*Long War patch*
  and *Mission stream · not editable* in place of the package's name, which no chip shows any more); Hide patch
  helpers; Clear map's Long War's patch levels part naming the view for one level or change; the Diagonal cover
  view's warning triangle naming the areas' way round (KB-22); the kinds of pieces (the patch levels' parts in place
  of "patch helpers: not at all"); *What a mission adds*; the keys table (Shift+P, Delete on a change, a patch part
  under V, G and R); *What it can't do yet* (the patch levels edited part by part, their scripts switched off) and the
  in-game limit of the hidden cover that doesn't follow its piece. No "New in" list is written: the release writes
  those.
- **Its pictures** ([take_shots.py](../../tools/release/guide/take_shots.py)): a new shot `patches` on the Bar's
  `patch_bar` takes `patches-list`, `patches-change`, `patches-block`, `patches-area` and `patches-switches` (every
  edit and switch undone after, the shot failing if any is left), and `views-list` marks the Patches row. Retaken
  because the editor no longer looks as they show: `views-list`, `effects-switches` and `spawns-switches` (the
  Patches row), `clear-map` (its Long War's patch levels row), `flags` (the *Long War cover block* chip) and
  `view-options` (its height); their sizes and descriptions in the page follow.
- **[README.md](../../README.md)**'s feature list has the patch levels.
- **[UI-GUIDELINES.md](../../UI-GUIDELINES.md)**: Patches among the views of their own; the pattern of a view that
  isolates a streamed level (the map dimmed and unpickable, the level's parts bright in their own colours and alone
  picked, its areas dashed with the picked one's gizmo and reach handle); the Patches view among the views shown only
  where they apply; a patch level's part under the same controls (what it refuses, in one sentence each); a thing with
  no place (a change, a script) switched in the list and the panel, never moved, Delete on it meaning Off.
- **[ARCHITECTURE.md](../../ARCHITECTURE.md)** against the plan's section 8: a row for the copy of a streamed level
  ([stream_copy.py](../../tools/bake/stream_copy.py): its lanes, `--areas`, `--script`, `tile_boxes`, the Build's
  `stream_copies`, `stream_tile_boxes`, `same_level`), `mapsini.drop_for` and `drops_of` in the config row, how the
  compiler hands the patch family its overrides and which lanes it writes, and the Patches view's row naming its
  keys, its step-aside, its row of `VIEWS` and its state.
- **[KNOWN-BUGS.md](../../KNOWN-BUGS.md)** KB-22: the way round through the Patches view as built (an area moved off
  the mark, shrunk past it or deleted, its level off; what else the area holds), the cause without the export's
  stale half (the streamed levels' volumes have had their places in the export since export 41), and F-371 beside
  F-162.
- **The page's wording** ([patches_wiring.js](../../tools/viewer/web/patches_wiring.js)): the hints, the dimmed
  ticks' reason and All on and All off's tips said "Clear map's Long War's patch levels"; they now say "Clear map,
  Long War's patch levels" ("All off (Clear map, Long War's patch levels): every level is off · All on streams them
  again"). The browser check quotes them ([browser_patches.py](../../tools/viewer/tests/browser_patches.py)), and now
  checks All off's hint and the head's tips too.

Checked: the browser check `patches` (`browser_smoke.py --only patches`) on a test server, passing; every guide
picture taken in one run on a test server with a scratch cache of export 59, `guide_tools.py compare` against the
page's, and the new and retaken ones looked at; the `node`, `repo` and `viewer` suites (the guide's tests among them:
each picture at half its pixels and every picture used); `guide_tools.py look` on `#patches`, its four parts and
`#views`, read picture by picture. The pictures whose part of the editor did not change are left as they were.

Known gaps, seen in the editor while taking the pictures and left for the branch's owner:

- A hidden cover block that its level's script names (a dumpster's) carries the *Mission script* chip, whose tip
  speaks of the map's mission script (moved, the script acts on the hidden original; deleted, the Build takes it out of
  the script); for a patch part a move keeps the reference and a delete switches the change off.
- A rework area's panel says "It holds 6 parts of the level: hidden cover block." (the kind not made plural).
- With a rework area deleted, the dumpsters' change reads "When every ARC_Dumpster_A in area 0, the first of them and
  every ARC_Dumpster_A in area 11 are destroyed, its hidden cover block goes with them" in the list and the panel, in
  place of its usual sentence.
- On a hidden cover block picked in the view, the piece panel's Save as prefab and Mirror buttons look as usable as on
  any piece; pressed, they are refused with the hint's sentence.
