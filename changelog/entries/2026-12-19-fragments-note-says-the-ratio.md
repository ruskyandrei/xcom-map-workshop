### The fragments note says about how many times its look's fragments a wall makes

The compiler's note on a wall's Smaller or Larger fragments (`fragments-preset`) said about how many fragments it
makes against its look's by counting the lattices' seeds; where a storey's split or a gap cuts cells, the Build makes
more than that (the stage's trial: a two-storey CROWN wall said about 40 against 24, and the Build made 50 against 24).
It now says the ratio of the cells' areas, "so about 2.0 times its look's fragments", which a storey's split and the
gaps cut alike, as the Build's counts bear out (2.08 and 0.42 times in the trial, 1.9 and 0.47 on the bake suite's plain
wall); the note's `count` and `look` stay the seeds, with `ratio` beside them
([made_edits.py](../../tools/editor/made_edits.py) `fragments_field`).

Checked: [test_compiler_fragments.py](../../tools/editor/tests/test_compiler_fragments.py) (the Bar's inside wall's
note, 2.0 times), the bake suite's [test_wall_fragments.py](../../tools/bake/tests/test_wall_fragments.py) counts.

Agent use: the note's words and its `ratio` in `mapmaker compile`'s kept compile report; nothing else changed.
