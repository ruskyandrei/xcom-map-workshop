### Shape checks: a game piece as its map has it is to judge

The S8 corner block's last check run had 12 must-be-none findings, all on the game's own pieces as their maps have
them: a stair's one-sided backs and its two materials in one plane, and four storefront windows that P3 took for a
solid hull. The maker can't fix a game piece's own mesh, so these findings now follow G3's rule: a made piece's fault
must be none, a game piece's is to judge.

- G2: the back of one game piece's face is to judge, and so is G6 for one game piece's two materials in one plane.
  Two different pieces in one plane stay must be none. ([check.py](../../tools/shapes/check.py), `GAME_OWN` in the
  finding's words.)
- P3: a pair of tiles counts as see-through when every face its rays meet is see-through, not only when the whole
  piece is. A window's glass now counts, though most of its piece is frame. A hull met only in the game's own pieces
  that soldiers walk or see through is to judge. ([play_checks.py](../../tools/shapes/play_checks.py))
- F5: a floor lost beside a made piece, with nothing of it drawn over the tile's middle, is to judge, as with a tile
  too near a tight curve's wall. A floor lost under a drawing that stands 150 or more over it stays must be none.
  ([belong.py](../../tools/shapes/belong.py))
- Checked:
  - tests in `test_checks` (Backs, Flicker);
  - the corner block's baked build now has 0 must be none: the P3, G2 and G6 findings are to judge, and one tile at
    each storey inside the curved corner is to judge under F5;
  - EXP-112's vault build keeps its F5 must be none;
  - the shapes suite.
- Known gap: G5 still holds a game stair rising through its floor's notch as a piece through a wall (must be none).
