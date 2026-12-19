### A placed model's weight counts its shadow map (KB-114 fixed)

A baked build's weight for a placed model (the manifest's `assetWeight`, the build log's line and the Build window's
box) left out each placement's shadow map, which the game holds: EXP-192's map was 13 % heavier in the game than the
figure. The shadow map is listed in the component's detail-level light data, not in a `ShadowMaps` property, which is
where the count looked. It now reads it there.

- [`model_weight.py`](../../tools/bake/model_weight.py): `own_light` takes each shadow map its component's LOD 0
  lists, with its texture where no other shadow map shares it (`shadow_users`); `WEIGHT_VERSION` 2.
- [Findings register](../../research/findings-register.md): F-695; F-577 marked fixed.
- [Known bugs](../../KNOWN-BUGS.md): KB-114 taken out.

Checked: EXP-192's played package measured again from its copy tool's record: 5,782,127 bytes in memory (5,081,635
before) against the 5,744,640 the game adds for its two placements, 0.65 % under; a relit placement's shadow map
texture (256 by 1,024, 350,053 bytes) is its own, a quick build's is its donor's, shared with 86 pieces, so only its
193-byte object counts. [`test_model_build.py`](../../tools/bake/tests/test_model_build.py) `ShadowMapWeight` holds
the rule and the figures in its note; `run_tests.py bake -k Weight`, `viewer mapmaking -k weight`.

How a user and an agent see it: the Build window's weight box and `mapmaker asset show`'s weight after the next baked
build; the forecast takes a placement's light from the last build's table, so it follows once a map is built again.

Known gaps: a build made before this keeps its old table until it is built again.
