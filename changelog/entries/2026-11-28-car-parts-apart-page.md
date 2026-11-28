### Linked pieces off picks a car's door, a flat-bed's side cover or a van's wall alone

The page took an assembly's every piece with it whatever the rail's Linked pieces switch said: a car's doors and light
bar, a flat-bed's side covers, a van's walls, a door's frame. Now only an assembly's core always goes together (a car's
or van's body and its glass, a door's leaf, a ladder); its other parts go with it while Linked pieces is on, and with
it off each is picked, moved, turned, copied and deleted alone, as any piece, and builds as a piece of its own (the
compiler's part, P1). No control is added: the switch already meant "one piece of a set". The broken props and car
parts plan, S22, stage P3.

- **The rule:** the new pure [link_rule.js](../../tools/viewer/web/link_rule.js) (`assemblyPlace`: a piece's place in
  its assembly, from families.json's `core`; `linkKeys`: what a piece joins), which
  [gizmo.js](../../tools/viewer/web/gizmo.js) `linkFinder` takes, so the selection, Delete, copy, paste, box select,
  Align, Ctrl and the wheel and the "Moves with N other pieces" chip all follow it; [app.js](../../tools/viewer/web/app.js)
  gives the gizmo each piece's place. A copy's core joins the rest of its paste by its link tag
  ([clipboard.js](../../tools/viewer/web/clipboard.js) `linkOf`: a part copied alone has a tag no other piece shares).
- **Words:** the Linked pieces button's tip ([index.html](../../tools/viewer/web/index.html)); the comments of
  [pick_step.js](../../tools/viewer/web/pick_step.js) and [pick_stack.js](../../tools/viewer/web/pick_stack.js); the
  guide ([guide.html](../../tools/release/guide/guide.html)): the rail's Linked pieces line, the chip's row, the kinds of
  pieces table (cars and vans, doors with a frame) and the Build's line on warnings, text only;
  [ARCHITECTURE.md](../../ARCHITECTURE.md)'s row of the families.
- **Checked:** `node`: [link_rule_test.mjs](../../tools/viewer/tests/link_rule_test.mjs) (a flat-bed's and a door's
  pieces with Linked pieces on and off, two pastes of a truck, a pool table, a partner that isn't there). Headless on a
  test server: [browser_controls.py](../../tools/viewer/tests/browser_controls.py) `car-parts` (on Bar, Linked pieces
  off: a click on the sedan's driver's door picks it alone with no chip, its body picks its glass too, a door's leaf
  and its frame each alone, the door copied and pasted alone is one piece; on: a click on the door picks the whole car,
  "Moves with 3 other pieces"), [browser_editing.py](../../tools/viewer/tests/browser_editing.py) `car-part-delete`
  (Linked pieces off: the door deleted alone, one undo step, the project saved and compiled with one delete, of no
  assembly, and no warning; on: Delete takes the whole car), and
  [browser_smoke.py](../../tools/viewer/tests/browser_smoke.py) `recipe` (a door's leaf alone with Linked pieces off,
  every assembly served with its core), `groups`, `box-select`, `copy-drag`, `typed-pose`, `destruction`,
  `map-buildings` and, on URB_PoliceStation, `light-bar`.
- The browser checks use Bar's sedan with its doors open (XComDestructibleActor_55, its driver's door 71), where the plan
  named a flat-bed's side cover: the checks run on URB_Bar, which has no flat-bed; the door is the same case.
