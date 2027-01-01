### Skip removed lighting sources in Quick Builds

[The copy writer](../../tools/bake/native_copy.py) excludes deleted
and moved originals when [generated geometry](../../tools/bake/frac_walls.py)
samples nearby light. Colour and shadow use the same surviving source.
[Optional wreck sampling](../../tools/bake/model_breaks.py) respects the
exclusions too. Narrowed KB-41 in [known bugs](../../KNOWN-BUGS.md).
Quick lighting remains flat and the donor can still supply the fallback.

See [lighting guidance](../../tools/mapmaking/skill/references/light-weather.md).
After `mapmaker build <key> --quick --json`, the manifest's
[light stage](../../tools/editor/build.py) reports sampled and inherited
counts with fallback examples. [Writer tests](../../tools/bake/tests/test_frac_walls.py)
and [report tests](../../tools/editor/tests/test_build.py) cover source
removal, an empty search and unchanged baking.
[EXP-278](../../research/experiments/EXP-278-quick-light-sources.md)
records two Farm builds and matched lab views. The remaining difference
is visible. No editor controls changed.
