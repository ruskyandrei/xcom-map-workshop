### The tile forecast's and the cut-out's notes put right

Words only. [model_tiles.py](../../tools/bake/model_tiles.py)'s notes on the forecast's bound said a forecast at the
bound takes a few tens of MiB; one of 114,075 tiles was traced at about a hundred at its peak, which they now say.
[material_make.py](../../tools/bake/material_make.py)'s notes on a cut-out's alpha are wrapped again and one long line
of `painted_alpha` split; nothing they do changed.

Checked by the bake selection of the model review cases, the DXT5 and the tile forecast tests, and the `repo` suite.

**Agent use.** None: no command, help or skill text changed.
