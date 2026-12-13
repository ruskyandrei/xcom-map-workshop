# EXP-147: What many copies of a heavy model cost the game a frame

13 December 2026. Two hidden runs on the LWR v3 lab copy (`--game lab3`), no other game running on the PC: a quick
prefab test build with EXP-146's model placed 24 times, and the game's own URB_Bar read the same way. Finding
[F-389](../findings-register.md).

## What was built

The model of [EXP-146](EXP-146-a-blender-model-in-the-game.md) (21,020 triangles, its vertices not joined: 62,966)
placed 24 times in a block of 6 by 4, 480 by 576 apart, on the prefab test stage: 504,000 triangles and 1.5 million
vertices, about what a whole game map's placed pieces come to (F-388). The Build made the model's two meshes once and
48 actors of them, each with the one custom material. Unbaked: a quick build.

## What was read

The engine's own timing (`stat unit`: the frame, the game thread, the render thread's Draw, the graphics card), off
two of the game's pictures a view, at 1280 by 720 under DXVK on a hidden desktop. The frame itself reads 16.13 ms
everywhere: the game's limit of 62 frames a second.

| Map | View | Game (ms) | Draw (ms) | GPU (ms) |
| --- | --- | --- | --- | --- |
| The block | nothing in view (sky) | 5.1 to 5.2 | 0.69 to 0.75 | 0.20 to 0.22 |
| The block | one model close, four partly | 5.6 to 5.8 | 0.83 | 0.31 to 0.35 |
| The block | all 24 | 5.2 to 6.0 | 0.92 to 1.09 | 0.41 to 0.48 |
| URB_Bar | the start view | 6.2 to 6.3 | 2.24 to 2.30 | 1.27 to 1.29 |
| URB_Bar | pulled back over the bar | 5.7 | 3.48 to 3.60 | 2.42 to 2.44 |

- **Memory** (the game's private bytes): 1,031 MB on the block, 1,212 MB on URB_Bar.
- **Loading**: bringing the level up took 0.47 s on the block and 0.52 s on URB_Bar.
- **Convex cooking**: the log has one "Cooking Convex" line for each of the model's two meshes, at one time stamp,
  not one for each of the 48 actors.

## What it means

- All 24 models in view add about 0.3 ms of Draw and 0.25 ms on the graphics card over an empty view: under a tenth
  of what URB_Bar's own view takes. A model's triangles are cheap on this PC; what the game's own map pays for is its
  hundreds of separate pieces, each drawn on its own.
- So one heavy model costs less a frame than the same triangles spread over many pieces would. What to count is
  pieces and materials (a draw each, in each pass), then triangles.
- Hulls are cooked once a mesh and size, so many placings of one model add nothing to loading there.

## Limits of the reading

- One PC, with a graphics card far beyond what the game was made for; the graphics card's times are small and are
  to be read against each other. A weak card would feel 504,000 more triangles more than this one did.
- A quick build: no baked light on the models. A baked piece reads its lightmap in the same pass.
- The stage draws no ground and has no sun shadow; URB_Bar has both. The comparison is of scale, not like for like.
- Not read: the time of a move or a shot beside the models, the game's turn processing with many of them.

The runs' pictures and logs stay in the lab folder; none is kept in the repository.
