### A moved landing's intro flight ends at its grounded Skyranger, not over the map (F-287)

On a project with landing zones of its own, the Skyranger that stays after the landing could stand over the
squad's tiles or well inside the map: the Build moved the base map's flight place with its landing as it was, and
some of the game's places are not at their landings' grounded Skyrangers (LSmallScout_River's first is beside the
squad, its third at another landing's Skyranger 7,700 units from its own).

- [tools/bake/intro_copy.py](../../tools/bake/intro_copy.py): `move_anchors` takes the map's landings and moves a
  place that stands more than `APART` (518, half the Skyranger's width) from its landing's grounded Skyranger from
  the Skyranger's place and yaw (`grounded`, which `missing_places` now reads too); the report's row names the
  `skyranger` and keeps the intro's own place as `saved`, and the tool's line says so. A place beside its Skyranger,
  and a run without `--map`, move as before.
- [tools/bake/tests/test_intro_copy.py](../../tools/bake/tests/test_intro_copy.py)
  `test_a_moved_landings_place_off_its_grounded_skyranger_moves_from_the_skyrangers`: the River's three places with
  each landing moved and turned.
- [The findings register](../../research/findings-register.md): F-287, with where the game's own landings and
  Skyrangers stand against the grid.
- Checked: the bake suite's intro tests; a quick Build of a project that showed it (its three places 1,093 to
  1,181 past the grid's edge, where they were 263 past it, 1,140 past it and 386 inside it). Played in an unattended run of that build in the LWR 2.x lab copy (out folder `<lab>\hidden-runs\forest-crash-sky`): the squad landed at the second zone with no Skyranger near it, the intro's one Skyranger (`SkeletalMeshActor_2`, based on the rig) stood at group 0's new place, on the ground past the map's edge, and the places it had before were empty.
- Known gaps: builds made before this change keep their places until built again; how the flight looks on other
  maps whose place stood off its Skyranger was not looked at.
