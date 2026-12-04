### The user guide: the Size tool and Mirror

The [guide](../../tools/release/guide/guide.html) gains the size tool plan's two editor features, and loses what they
made wrong.

- **New sections** under Pieces, after Groups and Align, both in the contents:
  - *Size: a piece larger or smaller* (`#size`): the Size tool (H, the tool strip's button under Rotate), a numbered
    picture of a face dragged and its legend (the button, the face dragged and the one that stays, the hint, the panel's
    Size section with its dimensions, its size against the map's own, Link axes and Reset size); one piece sized on
    its own axes and several on the gizmo's, stopped where turned pieces would need shear; what it sizes and what keeps
    its own handles (the button dimmed with the reason); what keeps a size; the size in the built map and the grid
    rule.
  - *Mirror* (`#mirror`): Alt+X, Alt+Y, Alt+Z and the Place section's Mirror row, the plane through the gizmo's pivot
    square to its axis, Shift for a mirrored copy, one undo step, lettering read backwards; a table of how each kind
    is mirrored (pieces, doors, ladders and physics props by place and facing, lights, effects and sounds, made
    pieces in their numbers and never upside down, cover blocks, a building picked whole or a box across the tile line
    or tile middle nearest the pivot with the boxes' panel's own row, landing zones, spawn points and diagonal cover
    marks on their tiles); what a mirror does to the grid rule.
  - A typical task, *Make a piece longer, or its mirror image* (`#task-size`).
- **Where the guide lists the controls:** the tool strip's legend renumbered for Size (twelve buttons; Axes and Pivot
  say what Mirror and a linked or typed size take from them) and Snap's mention of it (item 10); Snap's list of what
  it governs (the Size tool's handles, a typed size); the piece panel's legend renumbered for its Damage section,
  the Mirror row and the Size section, and the folds' list; the same-controls paragraph (H and Size, Alt+X, Alt+Y,
  Alt+Z); the keys table (H; Alt+X, Alt+Y, Alt+Z); the window's legend (the tool strip sizes).
- **What these features made wrong, put right:** "What it does" (pieces are sized and mirrored), the limits ("The
  game's pieces move and turn only. No resizing" now says they are moved, turned, sized and mirrored, not reshaped),
  the made pieces' introduction and their list (they mirror; the Size tool is dimmed for them, their own handles size
  them), the Off the grid chip (a sized piece), the grid rule (a mirror across a tile line or tile middle keeps the
  grid, another size never; Game pose and a sized piece), the Kinds of pieces table's note (the game's pieces are
  sized and mirrored), a building picked whole (its panel's Mirror row), and Alt+X and Alt+Y in the landing zones',
  spawn points' and diagonal cover marks' lists.

Pictures ([shots/](../../tools/release/guide/shots)): new `size-tool` (a diner table in the Bar's back room under
Snap 24, its far end dragged out four steps and held: the lit handle, the opposite one, the hint, the panel's Size
section), `mirror-before` and `mirror-after` (the car park's sedan with its passenger door open, picked, then after
Mirror X: the door on the other side, the number plate reading backwards); taken again `rail` (the Size button) and
`piece-panel` (the Damage section, the Mirror row and the Size section). Kept: the rest. `window`, `views-list`,
`effects-switches`, `spawns-switches`, `prefabs` and the other pictures that show the tool strip still show it without
the Size button; their legends don't number its buttons. The full run also showed pictures behind for other work, left
for a whole pass over the guide: `flags` (no Damage section), `fog-colour` (the looks' cards laid out anew) and
`clear-map` (no Long War's patch levels row).

[take_shots.py](../../tools/release/guide/take_shots.py): new shots `size-tool` (the face drawn out a few pixels at a
time until it has gone its steps, then Esc: nothing changed) and `mirror` (two pictures, undone after), after
`group-align`, with the constants `SIZE_TABLE`, `SIZE_FACE`, `SIZE_STEPS` and `MIRROR_CAR`; `rail` numbers the Size
button and `piece-panel` the Damage section, the Mirror row and the Size section; the docstring and ORDER's comment
name the new pictures.

Checked: a full run of take_shots.py on a test server with fresh stores, every shot through `prefab-builder` taken
(the new ones in their place after `group-align`, and the shots after them as before); it stopped at
`mission-objects`, whose map (URB_SlaughterhouseA) the server's cache asked to prepare first, so that shot and
`diagonal`, neither changed here, were not taken. `size-tool` and `mirror` taken again on fresh stores with the final
code. Alt+X on a box picked in the Buildings view checked on the test server (mirrored across the tile middle nearest
the pivot, one undo step). Every new and retaken picture looked at, and the pictures compared with the guide's
(guide_tools.py compare and sheet); `python -B tools/run_tests.py viewer -k guide`, `release` and `repo`; the page as
published photographed at each changed section (guide_tools.py look). Known gaps: the last release's zip still
carries the earlier guide; the published page changes when main is pushed.
