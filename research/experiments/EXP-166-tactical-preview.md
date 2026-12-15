# EXP-166 · Directional cover and step-outs in a fresh battle

15 December 2026. One turn-one Waterworks Abduction battle in a separate LWR 3 lab copy,
quick build revision 17, ordinary ground soldier against a Sectoid, intact geometry. Read unit
locations and cover flags in the log, selected each shot without firing and opened its breakdown.
Compare with the [pair query](../../tools/bake/tile_pair.py) in both orders offline. The grid has
60 by 48 by 16 cells. The 84 ordered reference directions gave 34 visible on the bridge and
28 in the channel, with eight and fourteen blocked respectively. Two quick revisions agreed.

| Shooter → target (grid level) | Prediction | Battle evidence |
| --- | --- | --- |
| 31,45 → 32,38 (0) | High north | Full cover |
| 25,39 → same (0) | Low east | Partial cover, despite the same full shield icon |
| 29,43 → same (0) | High north | Full cover |
| 34,37 → same (0) | Flanked | Flanking entry and no cover entry |
| 34,43 → same (0) | Blocked | Hidden target and no shot offered |
| 41,33 → 37,35 (3) | Via left, low | Partial cover and no flank. Exact origin unresolved |
| 37,35 → 41,33 (3) | Standing, high | Full cover and no flank. Exact origin unresolved |
| 37,35 → 36,34 (3) | Clear and left flank | Shot selection logged a left step-out and flank. No cover entry |

The last case initially logged no flank after unit placement. On selecting the shot the step-out
log reported a flank to the left, and to the right in reverse. The breakdown named Point Blank.
That evidence alone cannot attribute the absence of cover to a particular modifier. The two longer
bridge cases also logged a discrepancy between line testing and recorded visibility. Treat the
origin and LWR list as separate questions. No breakdown directly named the compass side.

The reverse channel shots, Data Recovery cleanup, plain EW, diagonal masks, unusual units and
sight-radius boundaries were not checked in battle. No projectile impact was measured.
See [F-413](../findings-register.md#f-413--cover-for-a-shot-and-the-shield-at-rest).
