### A made shape cut for the floors keeps its doors and windows

Found while making the made shells plan's corner block (stage S8): a facade wall of two storeys cut at the floor line
by `cut_for_floors` came back with no openings in either storey, so its door and windows were walled up.

- [make.py](../../tools/shapes/make.py) `cut_for_floors` (`_cut_part`, `_openings_on`): each opening of a sweep or a
  turn goes with the side of the cut it stands on, its t (the length along the profile from its first point) counted
  from that side's own profile, so a lower storey keeps its door and an upper one its windows. A cut that would cross
  an opening is still refused, as before.
- Checked by a new test in [test_make.py](../../tools/shapes/tests/test_make.py) (a two-storey wall with a door below
  and a window above, cut at 176: each side keeps its own, both build; a door reaching past the cut is refused) and
  the shapes suite.
- Known gap: an opening on a closed profile's run that goes on past the profile's first point is carried by its t
  alone; no part made so far has one.
