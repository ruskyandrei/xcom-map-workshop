### Look up the XComGame export once per source package

The [volume](../../tools/bake/native_copy.py) and [ground](../../tools/bake/frac_walls.py) builders
now share the validated top-level XComGame export on their source reader. Both still consult the
growing import table first, including imports added after the first lookup. Class, default and
archetype imports keep their order. This affects work inside the existing editor and mapmaker Build,
with no new agent control or output format.

Checked with [reader and import tests](../../tools/bake/tests/test_native_copy.py), the static-mesh
ground, rebuild volume and diagonal cover fixtures, and the repo suite. The checks cover nested,
missing and duplicate packages, independent readers and late imports. No game run.
