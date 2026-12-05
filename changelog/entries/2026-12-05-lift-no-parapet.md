### An alien lift keeps its loops at a parapet

The parapet pass of the invisible ladders' Build ([native_copy.py](../../tools/bake/native_copy.py)
`ladder_parapets`) counted a storey more for an alien lift whose top meets a parapet. The lift's ride has three
animations each way of its own and no get-off over a parapet (`XGAction_ClimbLadder.ChooseAnims`), so its loops stay
its climb less 3. The manifest's `ladderParapets` marks a lift. Found on the EXP-122 project's offline build: the
lift up URB_Bar's west wall got 4 loops for its 6 storeys.

Checked: [test_hidden_ladders.py](../../tools/bake/tests/test_hidden_ladders.py) `OverAParapet` gains a lift up the
bar's wall a tile from the ladder: both lines meet the roof edge and its loops stay 3.
