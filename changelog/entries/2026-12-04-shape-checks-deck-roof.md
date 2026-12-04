### The play checks take a named deck as a floor meant, even with nothing over it

Found while checking the made shells plan's corner block (stage S8): its roof is meant to be stood on (the Bar's own
ladder reaches it, as the game's city roofs are reached), and `check.py --deck` named it, yet P1 still listed "a roof
top is a floor" as must be none. P1 takes a tile as a roof when its floor is a piece of the top floor's list, or
when nothing of the building stands over it; `--deck` took the piece out of the first rule only.

- [play_checks.py](../../tools/shapes/play_checks.py) `deck_actors`, `Tiles.on_roof`: a tile whose floor is a piece
  `--deck` names (by its name or label) is never a roof.
- Checked by a new test in [test_play_checks.py](../../tools/shapes/tests/test_play_checks.py) (decks found by name
  or label and left out of the roofs), the shapes suite, and the corner block's quick build: its roof, named, is no
  longer a must-be-none finding.
