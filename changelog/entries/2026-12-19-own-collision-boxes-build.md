### The Build makes a model's own collision boxes as it makes its other modes

The asset library's stage C1, item 2. A model whose collision mode is `own` (its record's boxes, item 1) is built as
the other modes are: its solids go in the variant's mesh, baked under the placement's signed scale (a mirror and an
uneven scale too, a turned box as the hull of its corners facing out), shared between equal placements (the content
digest holds the boxes), given to the cut that holds each one's middle, forecast by the Build's tile emulation
(`cover-gap` from them), weighed with the mesh's body setup, and a change of the boxes alone makes a build stale.

- The compiler's `generated-model` note says "the n boxes of its own", and a space the boxes fill that the drawing
  leaves open is its note `model-collision-own-closed` ([model_edits.py](../../tools/editor/model_edits.py)).
- A wreck of mode `own` keeps its boxes on it under the breaking model's offset ([model_wrecks.py](../../tools/bake/model_wrecks.py)
  `placed`: `model_collision.moved_boxes`).
- Contracts section 26.3 ([editor-contracts.md](../../research/editor-contracts.md)); the
  [architecture](../../ARCHITECTURE.md) row of model_collision.py.

Checked by [test_model_own_boxes.py](../../tools/bake/tests/test_model_own_boxes.py): on the install's URB_Bar, two
equal placements sharing one mesh and three solids, a mirrored and unevenly scaled one its own, each box read back from
the package's body setup where it was asked for (the 30 degree one as the hull of its corners), a breaking model's
wreck whose own box its offset sized, turned and moved; the forecast of the same solids and of a wreck's, the weight's
body setup, a build made stale by one box moved. And [test_compiler_model.py](../../tools/editor/tests/test_compiler_model.py)
(the note's words, the mode in the report row, the cover gap from the boxes on and off a tile line, what a box past
the model fills noted). A project without the mode compiles and builds as before: no code path of another mode
changed.

For agents: the map maker's `check project` (its `models` part) and `asset show` read the mode through the same
forecast; the command that sets the boxes is this stage's fourth item.
