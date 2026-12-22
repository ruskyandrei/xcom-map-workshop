### Use the generated ground block in building floor lists

[The mesh writer](../../tools/bake/frac_walls.py) records the collision a ground piece actually has.
[The building passes](../../tools/bake/native_copy.py) use its own bounds and class, including when
the donor became a level actor. Edited volumes no longer carry the donor's listing onto a new shape.
Forced hiding uses those same bounds. A short drawn wall and a small slab also reproduced the distant
forced listing, so both use their own bounds there too. Ground-role shells remain excluded.

[Native package checks](../../tools/bake/tests/test_ground_measure.py) reproduced the omissions in
Commercial Street and Military Ammo and the distant inclusions in Bar. In both Quick and baked
packages the two donors now agree on volume 3, floor 0 in Commercial Street and floor 1 in Military
Ammo, including a retyped donor. Reopened unchanged, reprocessed and resized volumes, checked a
rotated block spanning floors, and reran the shell, model and wall controls. Agents can use
`mapmaker check build <key> --only floors` and its prefab form. The staged Quick prefab check passed
and the reopened stage listed its ground block on the upper floor.
The checker can miss a ground-floor omission, so the tests assert the actual entries as well.
Removed KB-63 from the [open register](../../KNOWN-BUGS.md). No game was started.
