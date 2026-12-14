### Investigated long quick and full builds

Compared completed builds and recorded a private performance plan for the editor. Both paths through
[the build tool](../../tools/editor/build.py) prepare [starting tiles](../../tools/bake/start_tiles.py).
The plan prioritises reusing [collision calculations](../../tools/bake/tile_world.py) in both modes and
avoiding repeated archive opens in [the lighting writer](../../tools/bake/lightmap_writer.py) on full builds.

Checked stage timings against the tile summaries, sampled both tile passes on the built maps and compared
lighting array reads byte for byte. The samples identify repeated work. End-to-end savings and game checks
remain for implementation. No installed behaviour, command or agent workflow changed.
