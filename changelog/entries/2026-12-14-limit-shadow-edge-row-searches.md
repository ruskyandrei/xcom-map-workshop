### Restrict large shadow queries to the relevant rows

The [shadow map search](../../tools/bake/shadowmaps.py) uses the edge samples' existing raster order to
find the first and last relevant rows. This keeps a wide-window query on a large surface from repeatedly
scanning a million edge samples. The same points are compared in the same order.

Checked 41 selected bake tests including the [wide and narrow search comparison](../../tools/bake/tests/test_shadowmaps.py).
Three large searches captured from a railway project gave bit-identical distances and step counts.
No game test. This change applies automatically to baked builds through the same editor and agent interfaces.
