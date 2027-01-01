### Recover older New map sources with their original fingerprints

After a digest mismatch, [starter preparation](../../tools/viewer/new_map.py)
can retry two [earlier Quick Build settings](../../tools/viewer/blank_source.py)
in isolated folders. Each attempt checks the game inputs and only an exact
match can be published. Existing sources and saved project bindings are
protected. [Playable builds](../../tools/editor/build.py) correct perimeter
flags left by earlier grid resizes. This closes KB-224 from
[known bugs](../../KNOWN-BUGS.md). See the [original comparison](../../research/experiments/EXP-276-release-rechecks.md).

Use [prepare help](../../tools/mapmaking/game_scene.py) or the
[installed skill](../../tools/mapmaking/skill/references/base-map.md).
`mapmaker prepare --blank <key> --no-library --json` reports the
[matching method](../../tools/mapmaking/blank_maps.py), attempts and time
under `starterBuild`. Check `mapmaker needs <key> --json` afterwards.
If all three differ, keep the saved digest and restore the original local
package and matching source record.

[Store tests](../../tools/viewer/tests/test_new_map.py) cover mismatches,
failed writes, concurrency and both recipe versions. [Workspace tests](../../tools/mapmaking/tests/test_blank_workspace.py)
checked the command, a cold transfer and recovery through a Quick Build.
Three earlier LWR starters matched byte for byte. A version 1 package
also re-exported with a landing. Quick and baked outputs on two recovered
layouts kept every perimeter mark with no interior marks. Targeted editor,
bake, release and skill checks passed. Plain EW coverage used fixtures.
These checks were offline. No battle or new editor control was involved.
