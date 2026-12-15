# EXP-160 · A controlled test of Quarry grid height

15 December 2026 · [F-394](../findings-register.md) · KB-76

Rebuilt the landed Scout from [EXP-150](EXP-150-quarry-heights.md) with the unmodified tools at
`6aa8c8bc`. The two archived projects differed only in grid height. Made isolated Quick Builds from the
same layout at four heights with an 86 × 80 footprint. Opened each once as a direct Long War Rebalance
battle with six soldiers and no saving in the lab copy. Restored the temporary staging after each run.

| Levels | Intro done | Input back | Result |
| --- | --- | --- | --- |
| 21 | — | — | Virtual memory error at 5.50 s after successful spawn searches, exit code 3 |
| 18 | 14.21 s | 21.63 s | Six soldiers, turn one, selection changed |
| 19 | 14.15 s | 21.68 s | Six soldiers, turn one, selection changed |
| 20 | 14.28 s | 21.74 s | Six soldiers, turn one, selection changed |

Every package had 52,241 movement links and 75,056 queued tiles. The floor positions, flags at those
floors, cover, link destinations and link types agreed. The successful runs showed the normal evacuation
outline just behind the rear soldiers. The difference between 20 and 21 is specific to this test.
The error text alone cannot establish which allocation failed or a universal safe grid size. The editor
warns from 21 levels and leaves the authored grid intact. No campaign or other footprint was tested.
