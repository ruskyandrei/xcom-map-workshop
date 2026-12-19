### The contracts say how a baked Build lights a made piece's inside faces

[editor-contracts.md](../../research/editor-contracts.md)'s "A baked Build's own light" says what light the Build
writes for a made piece's inside faces since stage M3a (direct light through the piece, no bounce, in the lightmap and
the sun's shadow map, as the game's bake: F-830) and that the page draws a piece as built by those texels, a piece
broken in the editor since its Build being lit live until the next. A document only: no behaviour changes, and no
agent command (the result shows in a baked Build's pictures, `mapmaker shots`).

Checked: `run_tests.py repo`.
