### Linked pieces sized together keep their link

A piece that passes its damage on to another lists it in AffectedChildren: URB_Bar's pool table lists its top. When
both are copied, the table's copy lists the top's copy. The copy tool found that copy by distance: the copies had
to stand as far apart as the originals, within 32 units. Sized together about one pivot they do not. Doubled, the
table and top stand 253 units apart instead of 126, so the table's copy listed nothing, and breaking it could leave
its top standing.

- [native_copy.py](../../tools/bake/native_copy.py) `copy_children` carries the part's original place by the
  parent copy's whole move, its size and mirror included (`carried`). It takes the part's copy that stands there,
  within the same 32 units. A rigid move finds the copy it found before. A part copied by a move of its own that
  does not keep it in place against its parent, such as each piece turned in its own place, is no longer linked: it
  no longer stands where it stood against the parent.

Checked:
- [test_sized_copies.py](../../tools/bake/tests/test_sized_copies.py) `SizedBuild` copies the table and top doubled
  and turned a quarter about the table's place. The table's copy lists the top's copy, and the original table still
  lists its own top. Before the fix the copy's list was empty.
- The bake suite's native-copy, flags, car-parts, cover-block and transplant tests, which link copies.

Gaps: none known.
