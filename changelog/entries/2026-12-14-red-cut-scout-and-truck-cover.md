### Scout pillar and truck cover on Red Cut Quarry

The two private [quarry projects](2026-12-14-red-cut-quarry.md) use the full diagonal shields of
the River Valley landed Scout and Dirt Road wreck at their intact pillars. One landed column shifted
slightly to give both marks a wall hit. The main doorway keeps its straight cover. The loaded and
empty tippers use high bonnet blocks matching the cement mixer's front collision.

The first landed build lost two marked destinations and kept a floor in mid-air. The rebuild
leaves the two tiles above each mark alone, so they still held the original scenery's collision.
When the project clears the base pieces, [the builder](../../tools/bake/native_copy.py) now asks
the [diagonal writer](../../tools/bake/diagonal_keep.py) to recalculate that space with the mark.
The [regression test](../../tools/bake/tests/test_tile_rule.py) checks a stale obstruction, a real
ceiling and a tile already due for a rebuild.

The existing `mapmaker build` command uses this fix. The
[map-making cover guide](../../tools/mapmaking/skill/references/cover-audit.md) explains the
comparison and how to use `mapmaker cover why` with `--diagonal`. Checked the stock maps' stored
directions, then the shields, step-outs, door links, sight and routes on workspace quick builds.
The projects still need a lit build and an in-game check. No game installation changed.
