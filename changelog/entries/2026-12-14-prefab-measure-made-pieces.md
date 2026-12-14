### A prefab with made walls, floors or ground is measured by what it draws (KB-77)

- [prefab_bounds.py](../../tools/viewer/prefab_bounds.py): the prefab measure (the size a saved prefab is given,
  the footprint a paste and the prefab test go by) boxes a wall, floor or ground shape made from numbers by its own
  numbers (`made_box`, the boxes the compiler gives the same pieces), placed where its donor's component stands at
  scale 1, as a made shape already was. It boxed them by their donor piece's mesh: a prefab laid out on 6 by 4
  tiles with a wall 6 tiles long measured 12 by 10, and a paste turned a quarter landed tiles off.
- [prefab_doc.py](../../tools/mapmaking/prefab_doc.py): a generator's prefab no longer explains a size that
  differs from the one declared by that cause.
- KB-77 is out of [KNOWN-BUGS.md](../../KNOWN-BUGS.md); F-395 is marked fixed in the
  [findings register](../../research/findings-register.md).

Checked: a test of a wall, a tall and a free-form wall, a floor, a patch and a ramp, unturned and turned a quarter,
each against the compiler's box of the same numbers
([test_prefab_builder.py](../../tools/viewer/tests/test_prefab_builder.py)); with the real library on a workspace's
server, the freight yard's two ground patches measure their own 64 by 64 and 19 by 13 tiles; the `viewer` and `repo`
suites and the prefab tests of the `editor` and `mapmaking` suites.

Known gaps: a wall's ends are taken in from its tile edges as free ends are, so a wall whose end runs through a
joint is measured a few units short at that end. Not seen in the game: a size is an editor matter.
