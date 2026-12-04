### Natural ground measures: heights of a built map

[kit_land.py](../../tools/shapes/kit_land.py)'s `heights` now reads a built map's package given by its path
(`map_package`), as well as an installed map by its name. A made ground's `meet` needs the ground of the cleared
map it stands in, and that map is a Build's, not one in the install.

Its drawn rays were also fixed. They started over everything in the map and met the inside of the sky dome first,
so every drawn height read as the dome's. They now start `DRAWN_FROM` (8192) over the level line, under the sky.

Checked by [test_land.py](../../tools/shapes/tests/test_land.py), which reads a package by its path. S8's cleared
part of DeepWoods read its ground at 0 under the rise, as the map's grass planes lie. Shapes suite run.
