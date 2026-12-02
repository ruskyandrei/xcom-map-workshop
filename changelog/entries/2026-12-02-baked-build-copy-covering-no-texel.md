### A baked Build no longer stops on a copy whose mesh covers no texel of its lightmap (F-292)

A reported baked Build of a project on a cleared URB_OfficePaper_EWI stopped in its copy step with numpy's
"zero-size array to reduction operation minimum which has no identity". Two of its copies were Act2_Pier_Asian's
flood lights (`FloodLight.Meshes.FloodLightA`). Each lamp reads a rectangle of 2 by 2 texels of its lightmap, and no
texel centre falls on its mesh. `extra_lights` in [native_copy.py](../../tools/bake/native_copy.py) found a copy's
lights from those texels and took their box without checking that there were any. Now it lists no light for such a
component: there is nothing of it to light, and the relight already leaves it out with its bake
([relight.py](../../tools/bake/relight.py), `Excluded`). Lights an edit adds or moves to the copy's place are still
listed by membership. Any baked Build with a copy of either lamp, into any map, met this; quick Builds did not.

Checked: the reported project's baked Build rerun here on main stopped the same way before the fix; a probe over its
staged map found these two copies, and no other, covering no texel; with the fix the same Build goes through to its
package, its relight leaving out the two lamps' copies and failing on nothing. A new test
([test_native_copy.py](../../tools/bake/tests/test_native_copy.py), `CoversNoTexel`) on both lamps in
Act2_Pier_Asian, as the map's own piece and as one from another map. Bake and repo suites. Not played. The register's
[F-292](../../research/findings-register.md) has the details.
