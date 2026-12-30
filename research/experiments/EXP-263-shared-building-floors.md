# EXP-263 · Checking adjacent buildings with shared floor pieces

30 December 2026 · Offline shape checks · F-1077

## Question

Can a walkway shared by two one-storey buildings be mistaken for an upper floor?
The cutaway rule in F-276 concerns a piece listed on two floors **of one building**.
A floor number in a shape report is an index across all the buildings checked.

## Reproduction

The [command fixture](../../tools/mapmaking/tests/test_shape_commands.py) gives two adjoining
one-storey halls the same name and a common walkway. Each has one floor list. Two walkway
tiles have plain links to the ground. Run the fixture with
`python -B tools/run_tests.py mapmaking -k a_floor_connecting_two`.

The original check reported two errors. P1 called the walkway a roof because the second hall
supplied the last floor list. P5 treated the first hall as the floor below that roof.
P1 now counts both walkway tiles as reached and zero as roof tiles. P5 keeps one finding
to judge because the walkway belongs to both buildings.

The [floor tests](../../tools/shapes/tests/test_play_checks.py) add a two-storey building
and a raised hall. Both orders retain the error for an actual roof listed on both floors of
the first building. The raised hall uses its own ground and ceiling. An exposed surface a
level above that ground still produces a roof candidate. The [camera tests](../../tools/shapes/tests/test_sheets.py)
exercise the report cameras and the picture sheet with two separate roofs and a one-storey hall.
Only the cursor's building loses its upper pieces. A piece also listed downstairs stays visible.

## Check on a baked map

An archived map had six buildings and eight floor lists. Two buildings had upper floors.
Of 35 P5 findings, 14 were errors because a piece on list 2 was also on list 7,
the last building's sole floor. All 35 were shared across buildings and remain to judge.
There were no duplicates within a building. P1 still checked 3,091 tiles and kept the
same nine unreachable. Thirteen tiles formerly classed as roofs joined the reached set.
The offline camera used the whole map and two cursor positions, eight turns each.

This checks report generation on existing data. The separate P1 rule for exposed elevated
surfaces still applies. Check intentional walking decks by name and inspect shared pieces
in battle before concluding how the game hides them.
