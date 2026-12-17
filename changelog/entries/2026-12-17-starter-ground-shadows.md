### Stop shadows repeating across the New map floor

The stock stage repeats a ground plane as the grid grows. Those copies initially
read one rectangle of the same baked lightmap. A prop's shadow could then appear
again nine tiles away, including on empty ground. A baked [Build](../../tools/editor/build.py)
now gives each repeated plane a [private copy of its lightmap texels](../../tools/bake/starter_lighting.py)
in the build workspace. Source packages, recipe hashes and Quick Build stay unchanged.

The existing mapmaker build workflow uses this fix automatically with baking enabled.
Look for the count of repeated planes in the build log. No new action or option is needed.
Checked [the build paths](../../tools/editor/tests/test_build.py) and
[a larger starter grid](../../tools/bake/tests/test_shell.py) for preserved actor indices,
unchanged source bytes and identical initial pixels in independent textures.
A disposable 63 × 63 bake had 49 distinct ground rectangles. All 14 relit copies
had different lighting, and the other 19 copies retained identical pixels.
This handles the starter's repeated planes only. It does not remove shadows baked
into other maps by the original game.
