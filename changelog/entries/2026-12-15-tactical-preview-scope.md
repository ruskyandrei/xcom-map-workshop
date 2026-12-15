### Settled the scope of the Tactical Preview view

Revised the private plan and offline mockup for a single entry in the editor's
[Views list](../../tools/viewer/web/views.js). Inspect, Sight & flank and Movement share
a camera and show one result at a time. The plan uses the current build only. It drops
build comparison and its storage and command proposals. The first stages cover tile
inspection, the [sight walk](../../tools/bake/tile_sight.py) and
[lean and flank checks](../../research/native/line-of-sight.md).

Checked the task selector, panel visibility, 42 example pair displays, route reversal
and four window widths in the private mockup. The game predictions still need battle
checks. This is planning work. Installed behaviour and agent discovery are unchanged.
The plan includes command, help, skill and behaviour tests for each new operation
alongside the [current checks](../../tools/mapmaking/play_checks_map.py).
