### The guide gone over for the fixes batch: the Flags group's sixth row, Align's Turn tick, the Missions note

The fixes batch's streams wrote the guide's text for their parts without taking its pictures again. This pass checked
that text against the code and the page, read the rest of the guide against the editor, took again the pictures whose
part of the editor changed, and put right what had fallen behind.

- **Pictures taken again** ([shots/](../../tools/release/guide/shots)):
  - `flags.webp`: the Flags group with its sixth row, **Hides with its building's floor**, ticked and greyed for the
    Bar's six dumpsters (they collide, so their floor lists them anyway), and the line under the rows; the legend gains
    the row as item 5, Reset flags becoming item 6. The Align row above it now wraps, as the page does.
  - `align.webp`: X and **Turn** ticked, the edge choice and Align on the line under the ticks (the row wraps in the
    panel's width), and the section's words saying what Turn does; mark 3 on the ticks.
  - `missions.webp`: the window's note gains its sentence on what an added kind is made from on a map without an
    abduction record.
  - Kept: `clear-map.webp` (the Bar's Triggers and scripts row still reads "2 touch triggers": the Bar's own level
    plays no voice line at a moment of the battle), `manager.webp` (its pack line shows New pack; the saved pack's line
    that showed a card number is not in it) and every other picture: the Bar's shots taken again on a test server (34
    of them, those that need no library, other map or build) show nothing the batch changed.
- **Text** ([guide.html](../../tools/release/guide/guide.html)):
  - Flags: the piece panel's item 4 names the hiding tick; the Flags item says a copy, a paste and a prefab keep it and
    a piece in no building floor shows it greyed (its row says why), under an id the legend links to.
  - Align: the picture's size and words. Lights: with several lights picked, what the light lights (item 9) stays the
    active light's, as its handles do.
  - Work on an upper floor, and the Build's warnings: the Build warns of a copied floor under something low, where it
    gives no floor (F-71's warning, now for the map's own pieces too).
  - Enable saving: the EXALT missions keep saving always on, and Long War Rebalance 3.00.00 beta 18 and later no longer
    save and reload them as they start (F-247).
  - Map packs: Uninstall.cmd on Long War Rebalance 3.00.00 beta 18 or later takes the pack's folder, and the drop-in
    line if it added one.
  - Make your first variant: the Bar is a good first map because the guide's pictures are of it, not because builds of
    it were played.
  - Read against the code and the page and left as the streams wrote them: the Map packs section and the share task,
    Clear map's Triggers and scripts, the Missions paragraph, Ladders' What counts as floor, Landing zones' Plain EW
    tick, the cover blocks' 128 tiles, the Buildings view's grey boxes, Align's item 3, Several lights at once, and
    the invisible floor placed or pasted.
- **[take_shots.py](../../tools/release/guide/take_shots.py)**: `flags` marks the sixth row (5) and Reset flags (6);
  `group-align` ticks Turn with X and marks the ticks as 3.
- **Checked:** every new picture looked at against its legend; `guide_tools.py compare` and `look` (the page as
  published at the Flags, Align, Lights, Missions, Enable saving and Map packs sections); `run_tests.py viewer -k guide`,
  `repo`, `release -k guide`.
- **Known gaps:** pictures stale from before the batch are left for a pass of their own: `box-select`,
  `buildings-view` and `cover-blocks` (19 November) show the tool strip, header and bottom bar as they were before the
  Views list, the logo and the Look switch, and `floors-all` and `floors-1` the Neutral look before the materials were
  drawn by their programs (27 November). The play window's own reason for the EXALT kinds' saving
  (tools/viewer/missions.py `SAVING_WHY`: "Long War saves and reloads EXALT missions as they start") still leaves out
  beta 18's change. The last release's zip (0.7.2) carries the earlier guide, and the published page changes only when
  main is pushed.
