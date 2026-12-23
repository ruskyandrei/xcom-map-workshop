# EXP-242 · Pod effects on upper floors shared with Data Recovery

23 December 2026 · LWR 3 lab copy · Full lighting build · F-1055 · KB-225

## Question

Does the EXALT removal action keep a particle effect hidden after the game
shows its floor? In [EXP-140](EXP-140-exalt-cleanup.md), the three vapour actors
had no building floor assignment. A new shared level placed four groups of
five vapour emitters and one webbing emitter on the second of four playable
decks. All 24 carried `FogPod`. The mission removed all four solid pods.
On two runs the empty sites showed stray plumes or a web. A soldier could
stand next to a radar array where the web was visible.

## Controlled comparison

Read the floor's `m_aCachedEmitters` directly. In a private copy, use the
[floor list writer](../../tools/bake/native_effects.py) to remove the references
for two whole groups, leaving two as controls. Compare the bytes of each
export after decompressing. Only the building volume changed. Keep the
three packages, placement, mission streams, tags, weather and lighting the
same between missions. Start each mission separately on the marked copy
using the [game test guide](../../tools/skills/game-test/SKILL.md).

Read the actor's `bHidden` and `bCurrentlyActive` and the component's
`bIsActive`. Match by full object path. Confirm the selected floor and
`LastShownFloor`. Use the camera above and below the same sites.

| Battle and view | Listed emitters hidden | Unlisted emitters hidden | Actors currently active | Components active |
| --- | ---: | ---: | ---: | ---: |
| Data Recovery at deployment | 0/12 | 12/12 | 0/24 | 24/24 |
| Data Recovery after going below and back up | 0/12 | 12/12 | 0/24 | 24/24 |
| Abduction with the deck visible | 0/12 | 0/12 | 24/24 | 24/24 |
| Abduction with the deck cut away | 12/12 | 0/12 | 24/24 | 24/24 |

The Data Recovery comparison showed a clean scorch mark at the unlisted
site. Neither still at a listed control clearly captured a plume that time.
The earlier runs with all effects listed showed the remnants. In Abduction
both unlisted sites clearly left suspended jets and a web over the lower
deck or water. The listed control cut away cleanly. The lab was restored
after each run.

## Consequence

The [floor visibility pass](../native/building-cutaway.md) can change an
emitter's hidden flag after mission shutdown. Component activity alone does
not establish visibility. Excluding the effect from every floor would
break the ordinary mission. For a shared upper deck, retain the physical
pod, person, light and impact mark and omit the separate effects if needed.
The engine-level interaction is open. This test did not change the removal
action, establish behaviour on every mission kind or test a tactical reload.
