### The EXALT plan's three combined runs prepared (EXP-125 to EXP-127)

The EXALT missions plan's game runs R2 to R7 become three projects, each one game session on the LWR v3 lab copy. Each
is made by a script in [tools/editor/examples](../../tools/editor/examples) and built quick into a scratch store, with
notes in the "prepared" form:
- [exp125_project.py](../../tools/editor/examples/exp125_project.py), [EXP-125](../../research/experiments/EXP-125-data-recovery-combined.md):
  Police Station's data recovery. Hold area 1 is moved by EXP-55's rule, then its volume is sized to 9 by 4 tiles round
  the encoder by `box`. The level's own landing is moved ten tiles by a zone with `mission`, and the fast-rope intro's
  copy follows it. The data relay is set to 3 turns and first, the transmitter to second.
- [exp126_project.py](../../tools/editor/examples/exp126_project.py), [EXP-126](../../research/experiments/EXP-126-covert-extraction-combined.md):
  Liquor Store's covert extraction with the triggers cleared, each edit in its own part of the map:
  - the map's landing moved by a zone marked Plain EW, six tiles and a quarter turn, the evac following it;
  - array 4 and the operative's point moved by EXP-124's rule;
  - array 1's reinforcement points moved to the street east of them;
  - array 3 deleted, and a copy of array 1 numbered 3 added near that set's points.
- [exp127_project.py](../../tools/editor/examples/exp127_project.py), [EXP-127](../../research/experiments/EXP-127-exalt-kinds-added.md):
  data recovery and covert extraction added to a copy of one of the editor's generated maps. Each donor's landing is
  put where the map's landing stands, and every hold area, array, operative's point, reinforcement point and pod on
  free floor.
- [exalt_runs.py](../../tools/editor/examples/exalt_runs.py) (new) holds what they share:
  - the command line, and the save, compile and quick build;
  - what the Build's reports say;
  - the free floor a compiled project leaves (`Ground`: free tiles, the nearest free tile, a landing zone that fits);
  - an object's height over its floor on its own map.
- [EXP-55](../../research/experiments/EXP-55-moved-capture-point.md) and
  [EXP-124](../../research/experiments/EXP-124-moved-array.md) say they were folded into EXP-125 and EXP-126.

Checked: each project compiles with no warning of its own (EXP-127: none beyond the copied project's own, and no
`mission-donor-place` or `mission-donor-points`), and each builds quick. Their reports were read: the moved and turned
evac parts, the level landing's moves and the intro's moved flight place, the sized volume, the values, the added and
deleted arrays' tiles, the donors' hidden rebuild volumes and the 15 actors retagged. Repo suite. Known gaps:
- the compiler's `mission-evac` note counts a trigger volume that a clear of the triggers takes out of the level (the
  Build moves the others only);
- for an added kind, the base map's tiles are also rebuilt where each moved donor object stood on its own map, which on
  this map is a place where nothing changed;
- none of the three is played yet.
