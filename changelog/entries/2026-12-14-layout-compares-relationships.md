### Generate compares how pieces relate, not only where they stand, and says when it can't tell (KB-86)

- [map_generator.py](../../tools/mapmaking/map_generator.py): the layout's name is versioned (`layout/2:<hex>`) and
  made from a graph of the saved project (`layout_graph`): each added actor (its records less their ids, names and
  links), each assembly (the records sharing a link tag, by the tag less its serial), each group (its flags, its
  break and the prefab it marks), each building (one the page made, less its id), each base-map piece a group holds,
  and the links between them: group members, nested groups, buildings held, partners, assemblies. `canonical` labels
  the nodes the same whatever ids, copy serials and link serials a paste allocates and in whatever order things are
  listed: twins (alike in content and every link) are one node with their count, the rest are told apart by refining
  each label by its neighbours'. The project's other fields go in with any allocated id they name replaced by its
  label; the project's id, name, output names and creation time no longer count as layout. Where the labels can't
  tell every node apart, the layout has no name and says which pieces stand alike.
- `compare_layout` gives `sameAsLast` true or false only between two names of this version; a first generation, a
  last one of an earlier map maker, one that did not finish or had no name, or one now without a name gives null with
  `data.layoutComparison` {version, result, reason} and a `layout-unknown` note. map.json's `generated` and the run
  keep `layoutUnknown` with the reason. A group member, a nested group, a building or a partner naming nothing is a
  `broken-reference` warning. The summary says "another layout" when it differs. The generate command's help says
  what `sameAsLast` compares.
- KB-86 is out of [KNOWN-BUGS.md](../../KNOWN-BUGS.md).

Checked: the review's case as a regression in [test_map_generator.py](../../tools/mapmaking/tests/test_map_generator.py):
two groups of two with a member swapped between them, and one group's break flag turned off. Before the fix both gave
the same digest as the original (9e508a64... for all three), since only the groups' sizes were compared. `LayoutName`
now holds a paste-like layout (crates, a car with its partner and link tag, a cover block, nested groups, a prefab
mark, a pasted building, a map building, a base piece in a group): regenerated ids and serials with every list and
member list reversed keep the name; any piece moved, a map building's id, landing zones, a recipe, or another piece
named by the diagonal cover change it; so do, each alone and each to a name of its own, a member swap, the break flag,
the locked flag, the prefab mark's revision, another or no partner, another nested group, a building no longer held,
a link tag split or renamed, and another base piece. Duplicate crates stand as plain copies (grouped or not) and are
named; duplicates each with an alike cover block in alike groups have no name and the reason names them. References
to nothing are four findings. `compare_layout` is checked for first, same, different, an earlier version's name, an
unfinished and an unnamed last generation, and a layout without a name. `Generate` checks that a last name of an
earlier version gives unknown, then the next generation the same. The install-gated spine test
(`run_tests.py mapmaking --install -k test_the_spine`), which pastes a prefab twice in the real page over two
generations, still gives `sameAsLast` true. The `mapmaking` and `repo` suites pass.

Agent use: `mapmaker generate --help` says what `sameAsLast` compares and when it is null; the answer's
`data.layoutComparison.reason`, the `layout-unknown` note and the `broken-reference` warning say why. Exercised through
`map_generator.generate` and `mapmaker.main` against a stand-in editor, and on the game's page in the spine test.

Known gaps: two layouts whose pieces a label refinement can't tell apart, yet are not twins (alike pieces each linked
to alike pieces of their own), are reported unknown rather than compared; the first generation after this change
compares with none.
