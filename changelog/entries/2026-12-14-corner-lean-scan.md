### The cover audit finds corner leans by itself

`mapmaker check cover` has a fourth list, [corner_leans.py](../../tools/mapmaking/corner_leans.py): over every full
cover the build stores straight along a side, whatever gives it (made walls, groups, the base map's pieces, a ship's
hull), each side with no step-out whose tile beside it is a floor on the soldier's level and whose lane ahead is open
at eye level (both tiles' sight bits read) is worked out again by the game's rule with what decided it
([tile_rule.step_out](../../tools/bake/tile_rule.py), the Build's own rule). A side held only by a corner catching the
forward probe is a review item (`corner-lean`, a judge finding: never a fault, since a corner can be meant), its
clearance measured up to 96 (a measurement, never a move), its kind `overrun` (a square face up to 12 past the probe),
`turned` (a face at an angle) or `wide`, and its confidence. A side held by a lateral obstruction, a floor test or a
probe still blocked at 96 is counted under what was left out, with its reason; a side where the stored tiles and the
rule differ is listed apart (`lean-stored-differs`); low and diagonal cover are counted and left out. What the lean
would give is the lane's open tiles up to six, and of them those the soldier sees now (its eye and the step-outs it
has) and with that one side added, by the game's tile walk over the stored static flags in memory: the new
[tile_sight.py](../../tools/bake/tile_sight.py), from research/native/line-of-sight.md (sections 2.3 and 3.1). Nothing
is written into a package. Each examined side is a row in `data.leans` with the build it read (project, revision,
projectSha256, packageSha256, buildRun, attempt, mode, current; a prefab test's id, translation and stage tile), and
`data.coverage.leans` counts directions, sides with and without a lean, candidates, positions and exclusions by why.

The audit also keeps the build's stored cover beside its report (`cover-words.json` in the attempt's run, a prefab
test's `cover-words-<test>.json`) and compares it with the one the build before kept (`data.coverChanges`, a
`cover-lost` review item for cover, high cover, a lean or a floor lost), so a fix shows what it gained and what it
cost elsewhere. `mapmaker cover why` explains both sides of each straight way (the lean, or what each lateral line and
the probe meet, where the probe clears, the lean's ground, against the stored bit, with the lane and its sight), in
words and in `data.tiles`, and takes `--prefab <name>` for a prefab's test build. Both run inside the build check's
frame: a stale save or a replaced package is a conflict, `data.inspected` names the run.
[cover_checks.py](../../tools/mapmaking/cover_checks.py) wires it; [ARCHITECTURE.md](../../ARCHITECTURE.md) names the
modules; [test_build_evidence.py](../../tools/mapmaking/tests/test_build_evidence.py)'s made-up reading of a package
leaves the stored cover out.

Checked: [test_corner_leans.py](../../tools/mapmaking/tests/test_corner_leans.py) on made-up builds worked out by the
tile build: a wall's full shield whose lean a corner 1.5 past the probe holds (first clear at 70), in all four
directions and on both sides, restored by bringing the joint to the tile line with that side the only change; a
position missing both; the controls (a continuous wall, a filled side, a drop, a floor the visiting order rejects, a
lane the far tile's bit closes, a diagonal mark, a working lean, a lean the rule gives where the stored tiles lack it) and a low prop backed by
the side wall whose tile turns from full to low when the wall goes too far; the rule asked once a direction and only
where a side is kept; then through `mapmaker check cover` and `cover why`, for a map and for a prefab's test, the
rows with the build's identity, the comparison with the build before, and no write into the package or the project
on a check that fails or goes stale. [test_tile_sight.py](../../tools/bake/tests/test_tile_sight.py) checks the walk.
Over copies of twelve local builds (read only) the scan gave the [corner scan's](../../research/experiments/EXP-153-corner-scan.md)
counts of high-cover directions, candidates and candidates that open sight on every one, each wall end it names as an
`overrun` of high confidence, and the sloping terrain and shaped pieces it sets apart as `turned`; on a 51 MB build it took 0.9 s after
a 6.3 s read of the package. The mapmaking, bake and repo suites passed.

Agent use: `mapmaker check cover --help` lists the fourth list and every field of a row, `mapmaker cover why --help`
the two sides; a check with corner leans ends with `next: mapmaker cover why <key> <i> <j> <level> ...`. The next
entry carries it into the shipped skill. Known gaps: only straight high cover is read; the sight comparison reads the
stored static flags with the lane empty, so a unit on the lean's tile, destruction, range and an enemy's real place
stay the battle's; a fix's movement changes are read with `mapmaker check build` and `check play`, not compared here.
