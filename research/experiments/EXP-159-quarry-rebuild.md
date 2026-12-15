# EXP-159 · Less time behind the black screen on Red Cut Quarry

15 December 2026 · [F-400](../findings-register.md) · Follow-up to
[the startup logs](EXP-157-quarry-intro-wait.md)

## Change one thing in the existing maps

Keep each full build's terrain, lighting, stored tiles, landing, dropship and mission
record. Apply [the ground refit](../../tools/bake/rebuild_ground.py) alone to a copy of
the main package. Play both versions in an isolated Long War Rebalance 3.00.00 installation
with the first landing zone, the same six-soldier squad, aliens on and saving off.
These are direct launches with [hidden_game](../../tools/lab/hidden_game.py).

| Mission | Package | Map queue | Game queue | Intro to HUD check | Intro to control |
| --- | --- | ---: | ---: | ---: | ---: |
| Crash | Original | 80,644 | 80,644 | 8.83 s | 10.34 s |
| Crash | Refit | 49,396 | 49,491 | 4.45 s | 6.02 s |
| Landed | Original | 80,643 | 80,643 | 8.83 s | 10.41 s |
| Landed | Refit | 49,283 | 49,295 | 4.52 s | 6.09 s |

The map queue counts distinct tiles in the main level. The game queue is the largest
logged before the intro ended, including work from the mission. Use the two time
differences from EXP-157. The HUD check is an estimate from the input log. The first
visible frame can differ. The first Crash run's screenshot timed out after input had
returned. Its timings come from the log.

## What stays in the rebuild

Only a cleared map with solid, top-only ground plates qualifies. Start at the bottom of
each column. Stop at gaps, partial occupancy, a different kind of piece, walkable floor,
cover, interaction points or movement links in either direction. Keep a layer under the
surface and a margin at exposed edges. The [cube fit](../../tools/bake/rebuild_fit.py)
can retain more at a step. Keep ladder tops first. Leave the original volumes alone
if the fit needs more actors, if scripts reference the plates or volumes, or if the
script references cannot be checked.

Read the written volumes back. No new tile may come into reach, including at diagonal
marks. Every tile that drops out must be in the protected interior. The game can
still rebuild tiles later. The stored flags and collision geometry stay intact.

## Rebuild from the saved projects

Quick Build of Crash and full builds of both variants gave the same map counts as
the refitted copies. Compare each final package with its original. The whole world
data container matched byte for byte, including movement, cover and sight flags.
Both kept all twelve ladder checks, the same other actors in the level list, the
same map picture and the same dropship package. No script reference named a volume
removed from the level.

The final Crash build took 6.06 seconds from intro end to control with 49,409 tiles
in the game log. The landed build took 6.09 seconds with 49,283 tiles and saving
enabled. Both responded to switching soldiers. The landed first turn saved and
reloaded. The log named the same map on load and the selected soldier changed again
afterwards. An earlier reload attempt selected an older lab campaign in the load
menu. For the successful check, select the test game's tab and verify the new
quicksave before confirming.

These are individual measurements. During two concurrent lighting builds one landed
launch took 13.35 seconds to control even with the smaller queue. Frame rate, mission
placement and other work vary. The checks cover the first turn and a new tactical save.
They do not establish compatibility with older saves or every change to terrain in play.
