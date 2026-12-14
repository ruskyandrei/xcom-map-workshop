### The cover rule says what decided each step-out side

[tile_rule.direction](../../tools/bake/tile_rule.py) takes an optional `sides` dict and, when given one, notes each
step-out side's tests in the game's order through the new `step_out`: a lateral obstruction (what each of the two
lines 96 and 60 over the floor meets, and how far out), a forward hit (the probe 68 to the side at eye height: its
start, what it meets, how far ahead, the face's normal), missing ground, a floor the build's visiting order rejects
(the tile holding the ground, and whether it has a floor when the build reaches this tile), a height difference (the
ground's height, the floor's and the difference), or clear. With notes every test runs, so a side held by a corner
also says whether its ground would pass. `forward_probe` is the one probe, and `clears_at` measures, at whole offsets
from 69 to 96, where it first meets nothing: a measurement only, never a move of a placed piece. The Build's answer is
the same with or without the notes: the side tests are the old ones moved into `step_out`, with the same traces in the
same order, and without notes it stops at the first failing test as before.

Checked: the new `StepOuts` tests in [test_tile_rule.py](../../tools/bake/tests/test_tile_rule.py) give each reason on
made-up pieces worked out by the tile build's two passes (a corner 2.5 past the probe, first clear at 71 and restored
by bringing the joint back; a post beside the soldier; no ground; a step 30 up; a beam that takes the floor of a tile
visited earlier), and for every direction of every floor tile there the same answer with and without notes as the
Build stored. Offline, the base commit's rule and this one gave the same answer for all 82,000 straight and diagonal
directions (with and without notes) and every tile's cover on two full built maps. The bake suite passed.

Agent use: none yet through `mapmaker`; the next change reads these notes for the cover audit's corner leans and
`mapmaker cover why`'s two sides of each way. The Build's own tile passes call the rule as before.
