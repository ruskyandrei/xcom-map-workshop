### Read lighting arrays once per archive and index pending inline edits

[The lighting writer](../../tools/bake/lightmap_writer.py) opens each archive on demand, closes it at
the end of the write and keeps only the current image and mask in the reader. Replacing an inline mip
retires its previous log entry by offset. [Fixture painting](../../tools/bake/lighting_fixture.py) uses
the same replacement rule. Agents see lighting progress on the existing build job and phase counts in
[the profile report](../../tools/bake/profile_build.py). [Test runner help](../../tools/run_tests.py)
lists the optional sweep counter. The diagnostic clock has no role in computing cached lighting.

Checked [archive lifetime, cancellation and edit order](../../tools/bake/tests/test_fixture.py), shared
textures, shadow maps, sunlight and [piece cache dependencies](../../tools/bake/tests/test_faster_bake.py).
The diagnostic archive stays available in the work folder. No game data format or bake quality changed.
