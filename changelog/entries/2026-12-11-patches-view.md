### The Patches view: Long War's patch levels shown, with what their scripts change, read only

A new view (the patch levels plan, Part C) shows the Long War patch levels the header's mission streams into the map,
and changes nothing in the project:

- Its row in the Views list (Shift+P) is there only while the header's mission streams a Long War patch level. Its
  list, under its row as the EXALT view's is, names each Long War level with its parts counted (hidden cover blocks,
  hidden ladders, rework areas) and its script's changes, one sentence each with the number of things each takes
  ("Every metal fence piece stops blocking sight", "Stretches 2 ladders a little so the game links them again",
  "Removes 13 pieces by name"). A script the export reads as one is one row, "Its script", with what could be read of
  it under it. A level's lights are one line that picks nothing, "3 working lights: they light nothing in the game"
  (F-372). The Firaxis levels of the mission are named at the list's foot, a mission level's with a button to the
  EXALT or Spawns view.
- A level picked dims the map and leaves it unpickable; the level's own pieces are drawn bright in their colours and
  picked with a click or Ctrl and the wheel, its rework areas drawn as dashed cubes (the cube the battle reworks).
- A change picked in the list outlines the things it takes in the accent colour (one it removes drawn as a ghost) and
  fills the panel: the sentence, the author's comment, what it looks for and how many each finds, how it chooses, and
  for a sight, cover or collision change the targets no rework area holds ("3 of 9 lie in no rework area: unchanged in
  the game", F-367, EXP-136). A rework area picked says which of the script's choosers look in it.
- A picked hidden cover block's panel says what it adds over the map: inside tiles the map's own piece already fills,
  it adds nothing ("Inside the dumpster: it adds nothing the dumpster does not give", F-371); else the tiles it covers
  the map leaves open. The piece panel of a patch piece (its chip now says Long War patch) has Show in the Patches view,
  which opens the view with its level picked.

Where: the view in [patches_wiring.js](../../tools/viewer/web/patches_wiring.js), its rules and every sentence
template (one for each `words` key of [patch_actions.json](../../tools/viewer/patch_actions.json)) in
[patch_rules.js](../../tools/viewer/web/patch_rules.js); the action table served at GET /patch-actions.json
([viewer.py](../../tools/viewer/viewer.py)); its row, key and step-aside in [views.js](../../tools/viewer/web/views.js),
its state in [editor_state.js](../../tools/viewer/web/editor_state.js), its hub runs in
[edit_hub.js](../../tools/viewer/web/edit_hub.js); the cutaway asks it how each piece is drawn
([cutaway.js](../../tools/viewer/web/cutaway.js)), Ctrl and the wheel its parts
([pick_step.js](../../tools/viewer/web/pick_step.js)), the keys ([navigation.js](../../tools/viewer/web/navigation.js));
the landing zones are not drawn while it is on ([zones_wiring.js](../../tools/viewer/web/zones_wiring.js)); the list,
panel and piece section in [index.html](../../tools/viewer/web/index.html) and
[style.css](../../tools/viewer/web/style.css); [ARCHITECTURE.md](../../ARCHITECTURE.md) has its row.

Checked with [patch_rules_test.mjs](../../tools/viewer/tests/patch_rules_test.mjs) (every `words` key has a template;
choosers by name, archetype, class through the level's class tree, layer, tag, filter, a volume by its box, one of a
list; a map like the Bar's), the meshes' kinds the page reads ([patch_part_cases.json](../../tools/viewer/tests/patch_part_cases.json)
in [test_cover_helpers.py](../../tools/viewer/tests/test_cover_helpers.py)), the route
([test_sun_curve.py](../../tools/viewer/tests/test_sun_curve.py)), the `node`, `viewer` and `repo` suites, the new
browser check `patches` ([browser_patches.py](../../tools/viewer/tests/browser_patches.py): the blank map without
the row, the Bar's list and counts, a level isolated, a hidden cover block picked through its dumpster, the fences'
change outlining nine fences, the panel's words, the Barrens' thirteen removed pieces as ghosts) and the `diagonal`,
`step-pick`, `step-views`, `same-controls` and `grid-panel` checks; every change of the install's 90 patch levels
gives a sentence. The `grid-panel` check now picks an effect the Effects view draws
([browser_editing.py](../../tools/viewer/tests/browser_editing.py)): the first effect of the Bar's export 59 is a
landing's dust, which the Landing zones view draws.

Known gaps: what a hidden cover block adds is read from the last bake's full tiles and the map's pieces' boxes, so a
project's moved or deleted map piece is judged by its box; actors the export does not list (brushes, notes, narrative
volumes, a pod's abductees) are not counted, and choosers by collectible, narrative, prefab or children, and a volume
the script picks as it runs, say what they look for without a count. The view edits nothing: switching levels or
changes off and editing their parts come in later parts of the plan.
