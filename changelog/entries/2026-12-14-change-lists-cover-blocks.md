### Change lists add, size and delete cover blocks and blockers

A trial agent asked for a gate in a fence that had one long blocker behind all its sections found that a change list
could neither size, split nor add a cover block: `resize` answered that only a copy of a piece is sized that way, and
no operation made one. A change list now does with a block what a generator and the page do:

- [change_lists.py](../../tools/mapmaking/change_lists.py): two operations. `cover` adds a cover block (`kind` low or
  high), a blocker (`block`: stops movement, gives no cover) or an invisible floor (`floor`), its corner at `at` or a
  tile's low corner (`tile`, with `z`), `size` across from it, `heights` about its floor (the recipe's by default, none
  for a floor) and `deg`. `cover-set` sets an existing one's `size` (its corner stays), `heights`, `kind` (a floor
  stays a floor), or its `box` in the world for a block standing square to the grid (its corner and size across, its
  heights about its floor, which stays), with `was` as on the other operations. `delete` names cover blocks in its
  words, and `resize` on one now says to use `cover-set`.
- [change_things.py](../../tools/mapmaking/change_things.py): `cover` makes the record with the generator's `d.cover`;
  `cover-set` writes what the page's handles and piece panel write (cover.js `resizedCover` and `retyped`): a side
  moved in the list's snap steps from where it stood (continuous with snap off, each changed value said), a low
  side's move taking the corner along, a retyped block's height on its kind's steps moving to the new kind's, the
  record's recipe version kept while it makes the kind (a blocker needs version 2, as the page's `coverVersion`), and
  an older record of whole tiles written anew in units. `pair-cover` takes a block made earlier in the same list by
  its `ref`.
- [map_doc.py](../../tools/mapmaking/map_doc.py): `cover_problem`, the compiler's `cover_shape` on a record with the
  rule in words, holds both: `d.cover` now raises ValueError for a block the compiler would refuse (it used to leave
  that to the Build), and `cover-set` refuses one with the same words. An edit and a creation keep one rule.
- [project_view.py](../../tools/mapmaking/project_view.py): `inspect` gives each cover block's `cover` record (kind,
  size, heights) in `data.entries` and says it in its line ("blocker (no cover) 288 x 12 units, -12 to 96 about its
  floor"); a block's box is read through the compiler's rule, so records of whole tiles have one too.
- The skill ([editing-a-project.md](../../tools/mapmaking/skill/references/editing-a-project.md)) has the case "a gate
  in a fence with a blocker behind it" with its change list, and the operations in its list; the editor contracts'
  section 23 ([editor-contracts.md](../../research/editor-contracts.md)) says how a block's record is written.

Checked: [test_project_edits.py](../../tools/mapmaking/tests/test_project_edits.py) `CoverBlocks`, through
`mapmaker patch apply` on the made-up depot: a blocker added behind the fence's three sections (its record as
`d.cover` makes it, the rest of the copy as it was, inspect showing its kind and box); the skill page's list run as
written: the middle section replaced by a gate, the low block paired with it, the blocker shortened by its box to the
first section and a new blocker made past the gate, so no blocker meets the gate's tile, with the crates, the made
wall and the low block byte for byte and every other part of the copy unchanged; a kind change, a snap-fine size (96
in place of 100, said), sizes and heights as given with snap off, a box refused on a block turned off the grid's lines,
both blocks deleted; a zero size, one past 128 tiles, heights upside down, a box upside down, a block made a floor, a
floor given heights, an unknown kind, a piece that is no block and `resize` on a block each refused with nothing saved;
a field of the record the tool does not know kept; and a block made in a list paired by `ref`. `EachOperation` runs a
valid and an invalid change of each new operation. [test_map_doc.py](../../tools/mapmaking/tests/test_map_doc.py):
`d.cover` refuses what the compiler would. Before the change the skill's list stopped as a usage error (no operation
`cover-set`), and `resize` on the blocker as `not-sizable`.

Agent use: `mapmaker patch apply --help` lists `cover` and `cover-set` with their fields from the operations' table;
`mapmaker inspect <key> --kind cover` and `--target` show a block's kind, size, heights and box; the skill's
editing page names the operations and shows the fence case as a list the tests run.

Known gaps: not played in the game here (the record is the one `d.cover` and the page write, which earlier runs
played). `cover-set` does not split a block in one change: a split is a shortened block and a new one, as the skill
shows. The page's handles keep a side at least 8 units from the other; a change list is held to the compiler's rule
(more than 0), and the compiler's warning of a block under 4 units through is said by `patch apply` where the game
is at hand.
