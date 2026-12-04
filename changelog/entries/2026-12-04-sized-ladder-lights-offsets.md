### A sized ladder that gains a light no longer breaks a baked build

A ladder carries its size on its mesh components' Scale3D. URB_Bar's ladders save none of their own, so the copy
tool added the property among the component's tagged properties, ahead of its lightmap record, before it wrote the
lights the copy gains in a baked build. Those lights' places had been measured in the donor's bytes, so the new
GUIDs and their count went in 44 bytes too early. A copy of XComLadder_3 sized 1.15 as tall, where two of the bar's
lamps reach it, failed when the Build read the written map back (a singular matrix).

- [native_copy.py](../../tools/bake/native_copy.py) `clone_assembly` writes a ladder's Scale3D after the lights. A
  vertex lightmap's bulk records are moved by what that adds as well as by the lights.
- The bake tests' stubbed relight is the suite's [fixtures.py](../../tools/bake/tests/fixtures.py) `fake_relight`
  (moved there in the commit before this one).

Checked:
- [test_sized_copies.py](../../tools/bake/tests/test_sized_copies.py) `SizedLadderBaked` builds the case baked, with
  the relight stubbed. The copy's lightmap lists its donor's lights and the lamps that reach it, reads its own
  textures, and has the size on its component. Before the fix the build failed with the singular matrix.
- The bake suite's sized, ladder and archetype tests.

Gaps: none known. No map has a ladder with a vertex lightmap, so moving bulk records past a ladder's added Scale3D is
untested.
