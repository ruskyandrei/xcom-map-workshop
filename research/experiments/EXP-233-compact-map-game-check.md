# EXP-233 · Load and reload a compact full map

21 December 2026 · [F-1038](../findings-register.md#toolchain) · [Offline results](EXP-232-map-package-verification.md)

## Package pair

Use the painted-ground project from EXP-232. Keep its saved revision, full lighting,
full paint, project picture and intro fixed. Verify the standard build against its
manifest. Run [compact compression](../../tools/upk/package_edit.py) on private copies of
the main package and the intro. Compare both digests with the earlier compact build.
Compare uncompressed sizes, logical block positions and decoded bytes for every block.

| Full paint | Standard bytes | Compact bytes | Smaller blocks |
|---|---:|---:|---:|
| Main | 72,096,070 | 66,409,827 | 1,260 |
| Intro | 5,765,573 | 5,499,369 | 78 |
| Installed set | 77,861,643 | 71,909,196 | 1,338 |

All 1,340 blocks matched on decode. The other two kept their encoding. A new
[full build](../../tools/editor/build.py) in an isolated copy of the changed code,
without compression or paint flags, produced the same compact file digests. Its
manifest recorded `compact` alone, 1,066 written lighting receivers and zero failures.

## Three game sessions

Use the [game test procedure](../../tools/skills/game-test/SKILL.md) on the isolated LWR 3
copy. Back up the config files, stage both packages and the independent map and landing
records, and check the installed digests. Use the same six-soldier squad, Group0, Meld
and saving enabled each time. Close the game and check its restored config, profile
and saves before swapping the packages. These are single-player tactical skirmishes.
The game labelled the battles Alien Abduction Site. Campaign mission selection, pack
installation and loading a save across different builds were outside this check.

- **Standard.** The game streamed the matching dropship intro and deployed six units.
  A three-tile move reached cactus cover. The active soldier had cover value 50.
  A local blast broke a rock cluster and updated 37 tiles. Save with F10 and load
  the new quicksave. The game restored the same soldier at the exact logged location,
  with cover 50. The fractured rocks remained.
- **Compact.** The game streamed the matching intro and deployed six units at the
  other valid landing zone. A six-tile move reached cactus cover with value 50. The
  same blast on another cluster of the same type broke the rocks and updated 34 tiles.
  The new quicksave reloaded with the exact soldier coordinates, cover 50 and the
  same broken cluster. The sand, rocks, vegetation and shadows were visible at both
  sites. A fixed camera also showed the terrain at the first landing zone.
- **Compact with the optional 256 px paint limit.** A separate 53,162,603-byte
  full bake matched both previous reduced-paint digests. The game reached turn one.
  Compare the same wash and ripples at fields of view 68 and 32. The close wash
  showed softer sand grain. No missing area or hard join was visible in the sampled
  views. The squad obscured part of one close view. This run checked appearance only.

The first two logs showed the same counts of network-object, voice and online-game
errors and the same load-list badge fallback. See F-123 and the [earlier load-list
observation](EXP-205-the-closing-test-map-in-the-game.md). No new package error,
decompression failure or crash appeared. All three sessions closed normally.
After removing the two temporary packages and restoring the saved configuration,
all 53 tracked lab config, profile and save files matched their original digests.
