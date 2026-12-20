### A made piece's triangles too thin for a texel are lit where they read: the imported arch's corner line

Stage D2 of the asset library plan, for the thin black line EXP-205 saw down a corner of the closing test map's
imported arch ([F-878](../../research/findings-register.md), read offline in
[F-886](../../research/findings-register.md)).

- **The cause.** A lightmap texel belongs to the triangle that holds its centre. A bevel strip down the arch's leg,
  whose chart in the model's light atlas is a third of a texel wide, held none: no texel was lit for it, and the ones
  it reads in the game (bilinearly, either side of it) lay too far from any lit texel for the dilation to fill: black.
  Not a gap in the model: the leg is one closed surface. On the closing test map 1,542 such triangles turned to the
  sun read black at their middle, the models' fine parts most (leaves, spines, bevels).
- **The fix.** [`lightmap_texels.reach`](../../tools/bake/lightmap_texels.py) finds, for each triangle owning no texel,
  the texel centres within one texel of it that no triangle holds, each given to the nearest such triangle;
  [`relight.py`](../../tools/bake/relight.py) (`reached_texels`, `smooth_to`, `assemble_component`) lights them for a
  piece lit from nothing (a made wall, a placed model, a foreign copy): direct light, and the bounce of the gather
  points round them; those on inside faces by the break's rule. The record counts them (`texels.reached`).
- **What changes for a project built before** (a baked build): those texels of each made piece and placed model, and
  the dilation round them. A texel some triangle holds keeps its light.
- Documents: [ARCHITECTURE.md](../../ARCHITECTURE.md)'s relight, the module notes of `lightmap_texels.py` and
  `relight.py`.

Checked: [`test_lightmap_reach.py`](../../tools/bake/tests/test_lightmap_reach.py) (a sliver chart beside a face: the
texels it reads and none other, each to its nearest sliver; written light on a black atlas lit only with reach), and
`test_inside_light.py` `test_the_texels_a_triangle_owning_none_reads_are_lit_and_nothing_else_changes` (every piece
of the Bar's grown map relit with and without reach: only texels within four of the reached ones change), the bake
suite; the closing test map rebuilt baked: the arch's strip reads 3.9 to 4.6 between faces of 4.9 and 2.1, black
sliver triangles 1,542 down to 146 (the rest in shade or hidden between the crown's layers). Not seen in the game.

Agent use: no command changes. An agent sees it in a baked build's relight record (`texels.reached`) and in the game.
