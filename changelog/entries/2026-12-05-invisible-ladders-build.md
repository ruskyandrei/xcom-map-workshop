### Invisible ladders, the Build's side: a climb with no ladder to see, made from a recipe

The first stage of the invisible ladder plan to touch the tools. The Build makes an invisible ladder
([hidden_ladders.py](../../tools/bake/hidden_ladders.py)): a hidden `XComLadder` with its collision off, saved as
Long War's hidden ladders in `patch_bar` save theirs, with the climb's animation as its type (`eType`: ladder, drain
pipe or the aliens' lift), on a box mesh of its own package with no physics body, standing from its place up to its
height + 14, so the game reads its height as the height + 16. No scale on the actor or its component (F-322, F-319).
Its `LoopAnimations` follow the sized ladders' rule, now one function both call
([native_copy.py](../../tools/bake/native_copy.py) `loops_by_storeys`, split out of `ladder_loops`). Its tiles are a
ladder copy's: its foot tile seeded under a rebuild volume, its linked top tile under a one-tile volume first in the
level's list, and its climb checked by `ladder_order`. The written map is read back (type, loops, the mesh's height,
no scale, hidden with its collision off), and the manifest lists the ladders as `hiddenLadders`. The native edit's
`hiddenLadders` lane reaches the Build's `hidden_ladders`. The cover blocks' package maker takes a package name and
count, and their property writer an int ([cover_blocks.py](../../tools/bake/cover_blocks.py)).

Nothing in the editor makes one yet: the compiler and the page follow.

Checked: [test_hidden_ladders.py](../../tools/bake/tests/test_hidden_ladders.py), built in URB_Bar: three ladders
read back, a drain pipe 6 storeys to the bar's roof gets loops 3 and its top tile is rebuilt before its foot; the
bake's predictor finds both links on the built map; no trace of the tile build (cover, height, pathing, sight,
occupancy) nor the engine's line check meets it; the actor and its component save what `patch_bar`'s `XComLadder_15`
saves, in its order, but for the type and the collision switches. The sized copies', cover blocks' and native copy
tests pass.
