### Release lighting held by discarded copies

[Baked lighting](../../tools/viewer/web/baked_light.js) now reconciles attached added parts, shares
identical static LIVE wrappers and frees only its own buffers. [Replacement looks](../../tools/viewer/web/scene_pieces.js)
call back through [the page](../../tools/viewer/web/app.js), and [repair](../../tools/viewer/web/made_breaking.js)
keeps the source geometry. No history limits or project changes. The shared renderer also serves
`mapmaker shots sides <key> --look game`, with no command change.

The [probe](../../tools/viewer/perf_probe.py) on Bar repeated four 100-piece batches per look.
Game then Neutral went from 100–800 surviving copies to a steady 100, matching fresh Neutral.
Geometries stayed at 1,887 instead of reaching 2,687. Repeat with `--check-copies`. This isolates
static parts only. The mixed batch texture increase is still unassigned. KB-98 awaits merge.
