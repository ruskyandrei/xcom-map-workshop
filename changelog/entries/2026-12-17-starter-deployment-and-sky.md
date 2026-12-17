### Equip New map with a landing frame, evacuation area and sky

[The starter landing](../../tools/bake/starter_landing.py) places the frame, evacuation volume,
marker and player start together with the six existing soldier starts. It also brings the two halves
of the sky and an ambient light so the landing camera sees the horizon. The specialised
[donor reader](../../tools/bake/transplant.py) accepts only the verified ten-member landing
assembly. Other prefabs keep the same checks. The source and recipe handling are documented in
[the contract](../../research/editor-contracts.md) and [architecture](../../ARCHITECTURE.md).

The [overview](../../README.md) and [guide](../../tools/release/guide/guide.html) explain
the landing zone and the choice of Skyranger or Rope. In an agent workspace start with
`mapmaker blank --help`, then use the [mission operations](../../tools/mapmaking/skill/references/missions.md)
to change the intro. Check the landing records and Build summary. The
[release test](../../tools/release/tests/test_release.py) requires both package writers.

Checked [the actor and tile layout](../../tools/bake/tests/test_starter_landing.py), the
[browser workflow](../../tools/viewer/tests/browser_new_map.py), shell and transplant tests,
repository and release checks. The optional transplant ring was skipped. A 63 × 63 LWR lab
battle deployed six soldiers, accepted movement and completed an alien turn. A separate
fast-rope run used the second landing and reached enemy contact. Campaign selection, saves
and a plain Enemy Within battle remain untested.
