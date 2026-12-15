### Match the built floor owner by export

A floor record names its actor with its outer path. A collision trace can give the short name
of a different actor. [Tile evidence](../../tools/shapes/tactical_grid.py) now looks up the floor
export directly. The [inspector](../../tools/viewer/web/tactical_wiring.js) lists ambiguous
candidates without selecting them. Check the floorActor entry in poses with mapmaker tactical
tile --explain --json. Verified with a synthetic export, a quick package, page names and repo checks.
A missing or ambiguous scene counterpart still has no Select piece action.
