### Shape checks run on the two Claw prefabs, and what that run corrected in them

The made-shells checks (stage S2) were run on the two Claw prefabs as they are, on quick prefab test builds; the
findings, set against what was seen by eye when they were made, are in
[made-shells-checks-claw.md](../../research/made-shells-checks-claw.md): on the Bow 56 must be none and 350 to judge
(the flat roof plates seen from inside by their backs and lying over one another, gaps between the blisters' rims
and the plates, the roof tops floor tiles an alien reaches by a jump, made walls' ends flush in each other's faces at
corners, the roof edges over one another at the inside corners), on the gate 30 and 244.

What the run corrected in the checks ([check.py](../../tools/shapes/check.py),
[play_checks.py](../../tools/shapes/play_checks.py)):

- G1 from the battle camera: a tile seen only from a point off its middle is to judge, and a finding's place is a
  point that was seen, so its picture shows it.
- G5: a piece standing between two of a room's own tiles that join round it (a wall within the room) is to judge,
  with a line saying so; rooms record those pieces (`Tiles.rooms`, `partitions`).
- Tiles something fills whole are no room's or roof's floor tiles.
- P3: the tile beside a door's end is the wall's, not the door's (16 to spare round a door's box, not 48), so a
  three-wide door's neighbours no longer read as a door no one walks through.
- P7: a point light keeps no turn when a prefab is turned (the Build writes it unturned and refused the turned one).
- A finding seen from close by is pictured wider, so what is round it shows.

Checked by the shapes suite (new tests: a wall within a room to judge, a point light turned) and the repo suite.
Known gap: G5 still takes the Bow's portal frame for a piece through a wall (it stands in the opening two rooms join
through, between no pair of their tiles); the note says so.
