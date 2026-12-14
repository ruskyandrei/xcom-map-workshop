### Keep the exact floor normal for a line starting inside a hull

The [batched floor check](../../tools/bake/tile_batch.py) uses the original normal calculation when a downward
line starts inside a convex piece. The previous shortcut wrote positive zeros for two components where the
individual trace produced negative zeros. A comparison on a railway map caught the difference before lighting.
[Grouped query tests](../../tools/bake/tests/test_tile_rule.py) now compare the normal bytes as well as values.
All three passed. This is internal to the same quick and baked builds, with no change to agent commands.
No in-game check.
