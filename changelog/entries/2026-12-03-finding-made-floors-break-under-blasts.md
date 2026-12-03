### Made floors in a wood look break under blasts and leave a floor no one sees (F-294, KB-54)

From a report of rockets breaking a made office floor on a generated map, with soldiers then standing where it had
gone: the built map and eight of the game's maps read offline. The map's made floors and roofs save the game's
keep-whole setting and their donor's toughness, as the game's own floors do; the second floor's look, Police Station
2nd Floor, names wood (40 health), within reach of a blast's 35 world damage, where masonry and metal are not. The
game's floors, roofs and walls mark every fragment destroyable; only column meshes keep a core that is not, and no
corner or floor names an invincible toughness.

Written up in the [findings register](../../research/findings-register.md) as F-294, with the fix to make (made floors
and roofs that hold in battle by default, a tick to let one break), and in [KNOWN-BUGS.md](../../KNOWN-BUGS.md) as
KB-54 with its workaround (another floor look). Nothing in the tools changed.

Checked: the built map's 18 made floors and roofs (their setting and toughness), the 55 floor and roof looks' donors,
the fragments of 290 fracturing meshes on eight maps, EW's weapon config and the decompiled fracture and toughness
classes. Not played: which floor the reported rockets hit and how the game's own wood floor takes a rocket. Repo suite.
