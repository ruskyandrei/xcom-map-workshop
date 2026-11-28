### Break and Repair on a destructible prop

The broken props plan's stage D4 (S21): the piece panel's Damage section takes destructible props. Break (B) steps a
prop to its damaged look, where it has one, then to its destroyed look, where it has one; Repair makes it whole. The
view draws the piece in its look, and the project, copies, paste and prefabs keep it.

- **The rules**, new and pure: [prop_breaking.js](../../tools/viewer/web/prop_breaking.js) (`offered`: the looks the
  Build makes and the view draws, never a gone one; `nextState`; `assemblyState`: a car's or van's state from its
  members'; `memberLook`: how a piece is drawn in a state, a car's glass gone once the car is destroyed; the note and
  the hint's words), with [prop_breaking_test.mjs](../../tools/viewer/tests/prop_breaking_test.mjs).
- **The section** ([made_breaking.js](../../tools/viewer/web/made_breaking.js),
  [index.html](../../tools/viewer/web/index.html)): on a prop with a look, Break steps every picked piece that has a
  next look (a row of windows at once), as one undo step, and Repair mends them; the note reads "Starts damaged" or
  "Starts destroyed"; the blast size and Breaks further in battle are hidden; the section's words say what the game
  makes of it and, where a look is gone, that Delete does that. B does the same from the keys
  ([navigation.js](../../tools/viewer/web/navigation.js)). A car or van picked whole steps its body and walls; every
  member is drawn by its own look in the whole's state (its doors, back and glass gone).
- **Drawing** ([scene_pieces.js](../../tools/viewer/web/scene_pieces.js) `drawLook`): the state's mesh with its
  materials, the piece's own mesh with other materials, nothing, or the piece as it was, its own parts kept aside and
  put back.
- **The record** ([document_state.js](../../tools/viewer/web/document_state.js),
  [piece_records.js](../../tools/viewer/web/piece_records.js)): an override's `state` (no pose needed) or a copy's;
  applied when a project opens, cleared with the rest, counted with the pieces broken; copy, paste and prefabs carry
  it; Reset all mends it ([delete_reset.js](../../tools/viewer/web/delete_reset.js)).
- **The guide** ([guide.html](../../tools/release/guide/guide.html)): the Damage section on props, with one picture
  ([prop-broken.webp](../../tools/release/guide/shots/prop-broken.webp): the Bar's delivery van built destroyed),
  taken by [take_shots.py](../../tools/release/guide/take_shots.py)'s new shot `prop-broken`.
- [ARCHITECTURE.md](../../ARCHITECTURE.md): the Break row names the rules and the drawing.
- **Checked:** `node` (the rules; the page's validators); the browser smoke's `destruction` check, headless on a test
  server with the Bar exported at 52 ([browser_smoke.py](../../tools/viewer/tests/browser_smoke.py)
  `check_props_built_broken`: B on a window draws its broken glass, the note, no further step, the hint, the
  project's record, Ctrl+Z, a copy and paste carrying the state, Repair, a car picked whole to its wreck with its
  glass gone and back), with `typed-pose`, `recipe`, `adding` and `api-names`; `viewer`: the guide's test.
- **Known gaps:** a copy of a car or van draws each part by its own state (the Build makes the whole's); a piece in
  its broken look is lit live in the Game look, not by the swap's baked light.
