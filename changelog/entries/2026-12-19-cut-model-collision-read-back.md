### A cut model's collision read back (F-580), and each mesh's bounds holding its solids

EXP-192 asked whether a model the Build cuts into two meshes has its second mesh's collision in the game. Its played
package was read back offline: the second mesh carries its solids and is set to collide exactly as the first, and
the gun barrel that seemed to give no cover stands 73 to 113 units above the street, not 9 to 49, so the Build stored
the tiles under it open with no cover and the game read them so. One latent fault came out of the read: a solid given
to a cut by its middle could reach past that cut's mesh bounds, which is how the game finds a piece's collision.

- [`made_model.py`](../../tools/bake/made_model.py): `holding` grows each mesh's bounds to hold its own solids
  (`MESH_VERSION` 3, so every model's mesh is made again once); `solid_points`.
- [Findings register](../../research/findings-register.md): F-693 (the read-back), F-694 (the bounds); F-580
  explained.

Checked: [`test_made_model.py`](../../tools/bake/tests/test_made_model.py) (every solid of a cut model in exactly one
cut, inside its mesh's bounds; a cut whose triangles end short of its solid grows); on the install's URB_Bar
[`test_model_build.py`](../../tools/bake/tests/test_model_build.py) builds a placement cut into meshes and checks each
cut's body setup, bounds, actor, component and mesh against the first's; `run_tests.py bake -k made_model -k
model_build -k model_mesh`.

Agent use: no command or text changes; a build's meshes are bounded as before for a model whose solids lie inside
its triangles, and an agent's `mapmaker tactical tile` reads the same stored tiles.

Known gaps: the game's behaviour with a second mesh's solid at standing height was not played; EXP-196's notes name
a case for it.
