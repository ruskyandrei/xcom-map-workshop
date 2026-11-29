### A baked Build no longer shadows made pieces with the hidden donors of their looks

In a baked Build, a made ground patch (and any made wall or floor, or copy of another map's piece) could carry dark,
hard-edged shapes where nothing stands in the game: on LAbductor_FarmOutskirts a square of about 8 by 8 tiles in a
field and an L and a bar in a corn field. They were the shadows of the made pieces' donors (an office roof of
Act2_Pier, a balcony of URB_CommercialRestaurant, a wall of CSmallScout_Roadhouse), which the Build stages in the map
where they stood in their own, in no level's actor list, so the game never draws them. The relight's scenes left out
only the staged sources of copies of other maps' pieces, not those donors, so everything it lights from nothing took
their shadows (findings register F-268).

- [relight.py](../../tools/bake/relight.py) `unlisted_casters`: every shadow caster the persistent level does not
  list is left out of both scenes (as `sun_bake.listed_scene` already did), but the pieces the edit removes, which
  are out of the list too and stay in the scene before so their shadows leave the original bake.
- Checked: a test in [test_transplant.py](../../tools/bake/tests/test_transplant.py) (URB_Bar with a staged column of
  URB_PoliceStation: left out, and kept when the edit removes it); the reported project rebuilt baked into a scratch
  folder, its patch's sun shadow map read from the exported light: the building's, the corn's, the trees' and a rock
  plateau's shadows, none of the three shapes. The bake suite.
- Known gaps: not seen in the game since. Built maps keep the shapes until they are built again.
