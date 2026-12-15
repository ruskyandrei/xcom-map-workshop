### Share the built floor and stop rules

Moved BuildTiles from [build checks](../../tools/mapmaking/build_checks.py) to
[build_tiles.py](../../tools/shapes/build_tiles.py), keeping its existing import available.
Checked the move with moved_code, build checks and the repo suite. No command behaviour
or discovery changed. The existing check build command still reads the same graph.
