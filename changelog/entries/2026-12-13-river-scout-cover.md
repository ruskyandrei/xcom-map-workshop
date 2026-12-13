### Let cleared maps with a larger grid build when a floor flag has no height

The [initial movement pass](../../tools/bake/start_tiles.py) now skips destinations with a floor
flag but no floor record. A diagonal step to one of these tiles stopped the Build on two variants of
the River map. The [regression test](../../tools/bake/tests/test_start_tiles.py) reproduces that
failure and keeps a valid diagonal step.

[EXP-148](../../research/experiments/EXP-148-river-scout-cover.md) records the four Quick Builds and
the battle checks of two separate terrain corrections beside the Scout. Existing map packs are
unchanged. [KB-74](../../KNOWN-BUGS.md) tracks links from kept floors to a neighbour's old level.
