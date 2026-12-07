### The landing zones in the Game look: the Skyranger is drawn, and the view no longer stops drawing

Two faults of the Landing zones view while the Look is Game, both found in the editor's log (a page error at every
pick of a zone).

- **The Skyranger's copy threw.** The view draws the map's grounded Skyranger at its place as a copy of its piece
  ([skyranger_wiring.js](../../tools/viewer/web/skyranger_wiring.js), `draw`), made with three's `clone`, which copies
  each object's `userData` through JSON. In the Game look the baked light keeps a geometry and an interleaved buffer
  there (`baked_light.js`), and the buffer can't go through JSON: `Cannot create property 'arrayBuffers' on string
  'bakedScales'` at every drawing of the zones (shown, picked, moved), with the copy not drawn and whatever followed
  the drawing in that click left undone. The copy is only drawn, so it now takes no `userData`: each object's is
  set aside while the copy is made.
- **The view stopped drawing.** The Game look compiles its shaders before its first frame
  ([post_chain.js](../../tools/viewer/web/post_chain.js), `warm`) and draws nothing until that ends. It waited with
  three's `compileAsync`, whose wait throws in its timer when a material it waits for is disposed meanwhile, and
  then never ends. A redraw of the landing zones disposes their materials, so showing or picking a zone in the
  first seconds after choosing Game left the view drawing nothing until the look was chosen again. `warm` now
  compiles and waits itself, and waits for no material that was let go.
- Checked: [browser_skyranger.py](../../tools/viewer/tests/browser_skyranger.py) has a step in the Game look (the
  zones hidden and shown again, no page error, the Skyranger at its place), which failed before the first fix and
  met the second fault (it redraws the zones right after the look is chosen); the checks `skyranger`, `time-of-day`,
  `sky-choice` and `dense-lighting` pass on a test server. By hand, headless: the zones redrawn right after Game is
  chosen, no error and the look ready.
- Not done: no check of its own for a material disposed during the wait other than the Skyranger check's step.
