### Checked why a grenade can breach an 80 HP wall

[EXP-179](../../research/experiments/EXP-179-fast-food-wall-hp.md) and
[F-424](../../research/findings-register.md#damage-and-glass) record two HE throws at the
same spot in fresh LWR battles. The rebuilt packages matched the report and all 14 edited
pieces started at 80 HP per fragment. Only the Sapper throw breached the two walls.
The report did not establish whether the original thrower had Sapper.

The [guide](../../tools/release/guide/guide.html#durability) and the installed
[mapmaking reference](../../tools/mapmaking/skill/references/features.md#durability-in-battle)
now give the measured example. Agents can check starting HP through the existing
`mapmaker inspect` field `effectiveDurability`. No build or command behaviour changed.
Checked the repository, skill examples and mapmaking durability tests.
