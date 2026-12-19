### A made wall's break shows its inside faces lit as the game's walls do; a made room's dark floor is the game's rule

Stage M3a of the asset library plan, for the two lighting faults EXP-195 saw: findings F-830 to F-833 in the
[register](../../research/findings-register.md); KB-146 and KB-145 out of [KNOWN-BUGS.md](../../KNOWN-BUGS.md).

- **The cause, read from the game's own walls (F-830).** The game's bake lights a breaking piece's inside faces (its
  interior section, the faces a break shows) with direct light as though the piece itself were not there, for its
  lightmap's lights and for its shadow map of the sun, and gives them next to no bounce. The relight left a made
  piece's inside faces out as buried texels (black) and traced the sun to them through the wall (F-831).
- **The fix.** A piece lit from nothing (every made piece, a piece of another map) that is a fracturing mesh with inside
  faces has their buried texels lit by the direct light that passes through the piece
  ([`shadows.Passing`](../../tools/bake/shadows.py): its own triangles let the shadow rays through), no bounce
  ([`relight.py`](../../tools/bake/relight.py) `prepare_component`, `compute_component`, `assemble_component`), and its
  shadow map of the sun traced the same way ([`shadowmaps.py`](../../tools/bake/shadowmaps.py) `inside_samples`,
  `fresh_shadow_map`). Which faces are inside faces is
  [`lightmap_texels.inside_triangles`](../../tools/bake/lightmap_texels.py) (the mesh's interior index). The relight's
  record counts them (`texels.insideFaces`). A build whose sun turned traces the map's own walls' inside faces the same
  way now (F-833).
- **What changes for a project built before** (a baked build): every made wall's (and foreign fracturing copy's)
  buried inside-face texels, the texels within four of them that the dilation spreads to, its slot scale where an
  inside face is brighter than the rest (the other texels then stored under the new scale, their light the same), and
  its shadow map within 13 texels of them. Every other texel and every other piece is the same to the bit. A quick
  build gives a made wall one texel of a near piece's light for the whole wall, so its inside faces already drew as its
  faces do: nothing changes there.
- **The made room (F-832).** The game's buildings are lit inside by lights placed in them; their roofs cast into the
  bake, and a roofed space without a strong light (the outpost's shed) bakes dark. EXP-195's rooms were closed above
  their floors with no light: the bake gave the floor black by the game's own rule. Nothing changes in the bake; the
  [map-making skill](../../tools/mapmaking/skill/references/light-weather.md) says a room under a roof takes a light.
- Documents: [ARCHITECTURE.md](../../ARCHITECTURE.md)'s relight, the relight's and the shadow maps' module notes, the
  register's F-601, F-781 and F-783 and its "Open now", the support table of
  [asset-library-support.md](../../research/evidence/asset-library-support.md).

Checked: [`test_inside_light.py`](../../tools/bake/tests/test_inside_light.py) (a baked build of the copy tool on the
Bar, read back texel by texel: a made wall's inside faces lit by an added light and by the moon through the wall, the
same tests failing on the code before; a closed made room's floor black, a twin room's lit by a light inside it; every
piece relit with and without the rule, changed only on and round the inside faces), `run_tests.py bake` (the relight,
shadow, sun, made walls' tests), and the game's own walls of URB_TruckStop_EWI and URB_Bar lit from nothing against
their own bake (F-831). Not played: EXP-200's trial is built for it (F-834). Agent use: no command changes; an agent
sees the result in a baked build's relight record (`texels.insideFaces` for each made wall, in the Build's work folder)
and in the game look of a baked build's pictures (`mapmaker shots`); the skill's light page says a room needs a light.
