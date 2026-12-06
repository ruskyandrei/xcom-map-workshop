### Made shapes: cut_for_floors takes a sweep scaled alike all along, and says why it can't cut a swelling one

`make.cut_for_floors` refused every sweep with a scale on any path point ("its profile is scaled or rolled along its
path: cut it by hand"), so a swelling hull had to be split by hand, and nothing said what to split it into.

A sweep's profile is scaled about its path at each path point (one number, across and up alike) and runs straight
between them. A level cut at height c meets the profile at v = (c - base) / scale at each point, which differs from
point to point where the scale does. A sweep keeps one profile all along, so no pair of sweeps is the two sides of a
level cut. Making them lofts instead would not be the same shape either: a loft curves between its sections and has
no mitres. So a cut across a swelling sweep is refused, and the refusal says why and what to use instead.

- [make.py](../../tools/shapes/make.py) `_cut_part` and `cut_for_floors`:
  - A sweep scaled alike at every path point is cut as a plain one: its profile at the cut's height over the scale,
    an opening's height checked at its scale.
  - One scaled differently along its path goes whole to the side it lies on (its box from `made_shell.local_box`).
  - Where the cut crosses it, it is refused with the path points and the two heights on the profile. The sentence
    says to make it as two lofts that meet at the cut (each section's line cut with `make.split_line`), or to scale
    only parts that lie wholly above or below the cut.
  - A rolled profile is still refused, in a sentence of its own.
- The cut at a point of a profile (the first above the lowest height that serves) now counts the record's height:
  it compared a profile point's height in the record with the range in the world, so a record standing off the
  ground was cut at no point of its profile (the vault of the tests, 54 up, was cut at 500, not at its springing,
  404).
- Checked by `test_make.CutForFloors`:
  - a vault scaled 1.2 all along is cut at its springing (474) and its two sides meet there and keep the scale;
  - a vault swelling to 1.3 in the middle is refused, the reason naming the scale and make.loft;
  - a swelling cap wholly above the cut goes up whole beside a wall that is cut, and is refused once brought down
    across the cut;
  - the cut on the overlapping boxes is at the vault's springing, 404;
  - the shapes suite.
- Found making the made shells mocks (the crescent UFO plan's stage U0). The crescent's hull is lofts, which
  cut_for_floors leaves to be cut by hand.
