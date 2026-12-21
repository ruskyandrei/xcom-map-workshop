### Remove unused tile and shader lookups

Removed [`diagonal_index`](../../tools/bake/tile_rule.py),
[`World.bounds_near`](../../tools/bake/tile_world.py) and
[`Cache.shader_type`](../../tools/upk/shader_cache.py). Searches across tracked tools,
tests, research scripts, generator examples, documentation and history found no callers.
The diagonal placement table, component bounds used to include pieces in the world and
shader record layout remain intact.

Passed 32 [tile tests](../../tools/bake/tests/test_tile_rule.py) and three
[shader cache tests](../../tools/upk/tests/test_shader_cache.py) on synthetic data.
The release still includes the same 415 Python modules. These helpers were outside the
documented generator API and had no agent command or discovery path.
