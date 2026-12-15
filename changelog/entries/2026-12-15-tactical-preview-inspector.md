### Combined tile and shot inspection in the Tactical Preview design

Revised the private plan and offline mockup for two tasks under
[Views](../../tools/viewer/web/views.js), Inspect and Movement. Inspect keeps the
target fixed while the user tries different shooter positions. It shows the tile's
cover sides, the side that protects against this shot, line of sight and flank.
Only the shooter gets a lean marker and an adjacent firing tile. The design separates
the [unit visibility, flank and cover rules](../../research/native/line-of-sight.md).

Checked all 84 example directions against the [tile sight walk](../../tools/bake/tile_sight.py)
and in the mockup. Checked high and low cover on the same target, shooter offsets,
swapping direction, clearing a shot, route reversal and four window widths. The
predictions still need in-game checks. Planning only, so the installed editor and
agent discovery are unchanged. The plan includes a shared pair query, command help,
skill guidance and behaviour tests alongside the [existing checks](../../tools/mapmaking/play_checks_map.py).
