### EXP-193's trial of game materials by name is built (offline)

The last step of the first half of the asset library plan's stage M2: a private trial script builds, quick and baked,
URB_Bar with made walls, floors and ground shapes whose slots take game materials named by their paths, each case
beside an untouched twin, through the Build's `materialSlots` hook. The script, its notes and the builds stay out of
the repository; what the built package holds is F-596 in [the register](../../research/findings-register.md).

- The cases: a ground material and a prop's material on a wall, a ground material on a floor's top, a wall material on
  a ground shape, an inside wall material on an outside wall, a BLDG_Enterable brick on a fracturing wall, a material
  the fitness refuses (the expected failure), a break surface under three `DestroyedMaterials` choices (F-592's rule,
  none, the donor's left), and a tiling brick along a long wall and across a join.
- Every slot read back as asked; 13 paths came from 10 maps, 106 objects and 197,440 bytes.

Checked: the read-back of both Builds (each piece's lists and sections), `run_tests.py repo`.

Known gaps: not played; EXP-193 is the game run that judges it.

Agent use: none changes (a trial of the Build's hook; the second half gives agents the material by name).
