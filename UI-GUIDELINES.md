# How the editor looks and is used

This is for anyone who changes what the editor's user sees or does, person or agent: a control, a panel, a window, a
marker in the view. [ARCHITECTURE.md](ARCHITECTURE.md) says where the code goes; this says what the result should be
like. Section 1 is editing in the 3D view, section 2 keeping the interface one thing, section 3 panels, messages and
buttons, section 4 what to do before a larger change, and section 5 how to review every UI change.

It describes the interface as it is meant to be. A change that sets a new pattern (a new kind of handle, a new place
for controls, a new style) writes the pattern here in the same commit.

## 1. Edit in the view

- **What has a place, a size, a direction or a reach in the map is edited in the 3D view:** with the gizmo, with drag
  handles on the thing itself, or in a view of its own (Lights, Effects, Spawns, Landing zones, Buildings, Diagonal
  cover, Patches, the Map grid). Number fields stand beside the visual control for an exact value; they are never the only way, and a dialog
  of fields is not how a thing in the map is placed or sized.
- **Show a value where it is.** A light's reach is a shape round the light, a piece's tiles are marked on the ground,
  a building's floor is a box, a landing zone is drawn on the map. A number in a panel that could be drawn in the view
  is drawn, and the panel keeps the number for reading and typing.
- **The Snap setting governs every such edit**, as [AGENTS.md](AGENTS.md) says: continuous with Snap off, the chosen
  step with it on, for handles, gizmos and fields alike. The exception is a thing the game keeps per tile, which has
  no place between tiles: a diagonal cover mark, a spawn point and a mission object move by whole tiles and levels
  whatever Snap says (23 November 2026). While one is picked the Snap button shows that step (its badge 96, its tip
  saying why), and the user's own setting is back when it is let go; the mark's hint says so while it moves. A
  no-spawn volume is not one of them: the game reads it as it stands, so it is a box like the others and follows Snap
  (3 December 2026).
- **Keep the view readable.** Every handle and marker added makes the others harder to see and to click:
  - Only what is picked shows its handles. Nothing unpicked carries controls.
  - A kind of thing with many markers has a view of its own, shown when its row in the rail's Views list is on, and
    steps aside in the others. A new kind of marker joins the view it belongs to, or gets one, before it is drawn in the normal view.
  - Handles that would sit on each other are spread out, put on a stem or shown one set at a time. Two handles are
    never closer than they can be told apart by the pick distance (`HANDLE_PICK` in
    [`handles.js`](tools/viewer/web/handles.js)).
  - A colour and a shape mean one thing across the editor: a white handle sizes the thing it stands on, and the
    accent colour is what is on. A new marker takes the look of the meaning it shares, or a look nothing else has.
  - What a handle does is said in the hint line while it is held, not in a label standing in the view.
  - A made piece's size handles (since 21 November 2026): one white handle on a stem out of each face it is sized by
    (a wall's two ends, its top, its bottom under the floor line and the face toward the camera for its thickness; a
    floor's, roof's or ground shape's sides, top and bottom), the face's number moving and the opposite face and the
    piece's pivot staying. Its cut-outs' blue handles a set at a time: the picked gap's or hole's own handles, every
    other one's middle alone, which picks it. Its commands (Pivot to corner, Join ends, how a wall taller than its
    look is made) stand in its section of the piece panel.
  - A made piece's texture (since 21 November 2026): its surface's handles show only while its section's Texture
    mapping fold is open, and its size handles step aside meanwhile. The surface is picked by clicking it (Tab: the
    next) and outlined in the accent colour; on it a blue dot at the pattern's corner slides the pattern, a ring round
    the dot turns it and a white dot along the pattern sizes a repeat, in the Snap setting's steps. The fold holds that
    surface's mapping alone, its fields the exact values, and a note under its modes where the look makes a mapping act
    otherwise than it reads (a part of a larger texture, which a mapping repeats whole; a wall's side with no face):
    said, nothing disabled.
  - A ground patch's **Paint** fold sits beside **Texture mapping**. Opening either closes the
    other. While painting, hide the tile overlay and transform handles. Show a ring at the hit,
    a dashed inner ring for hardness and a white diameter handle anchored at the last dab or
    patch centre. Drag the handle or type the size under Snap. Label the temporary brush preview.
    Release accepts one stroke after the mesh check. Esc cancels a stroke or exits when idle.
  - An invisible ladder (since 5 December 2026): a thin column up its climb, a spine with a chevron pointing up under
    each storey's line and an arrow at its foot along its facing, in a colour nothing else has (periwinkle); picked, its
    end tiles are marked as a ladder's are and one white handle on a stem at its top sizes its height. Its Animation
    and Height stand in its section of the piece panel.
  - A hold area (since 5 December 2026): its box, tinted by its place in the mission's order (violet first, orchid
    second), picked by a click inside it in the EXALT view as a no-spawn volume is in the Spawns view; picked, the
    floor tiles it takes in are filled in its tint and its white face handles size it in the Snap setting's steps (the
    game reads it as it stands). Several markers of the Spawns or EXALT view are picked by Shift or Ctrl+click and box
    select, and the wave set a row of the EXALT view's list picked is ringed in the accent colour.
  - A mission's landing (since 6 December 2026, the Skyranger place plan's E1 to E3) is a tick on a landing zone, "<the
    mission> lands here", in the zone's panel beside Long War and Plain EW; the zone is drawn once, by its number, all in
    the objectives' violet, with the missions' mark (EXALT, a pill as tall as the number's badge) beside the number. A
    kept mission's level landing no zone ticks is drawn where its level has it, in violet with the EXALT pill in place
    of a number, picked and moved by the same gizmo and keys (its first move makes a zone of its own ticked for it).
  - A landing zone's own flight (since 6 December 2026, the Skyranger place plan's stage 2) is a Flight drop-down in
    its panel, the Skyranger's flight first, on a zone Long War lands at by its line with an evac (normal, inside or
    alternate); the ship's place behind the zone is drawn faintly with its path in while the zone is picked, not
    edited (the game's own layout), and the panel's notes say where it lands in pieces. Zone 1's panel says its flight
    lands at the Skyranger, whose panel picks it.
  - A view that isolates a streamed level (the Patches view, since 11 December 2026, for Long War's patch levels): the
    map dimmed and unpickable, the picked level's own parts drawn bright in colours of their own (hidden cover blocks in
    sand, hidden ladders in light blue) whatever the map's other switches hide, and they alone picked, by a click or
    Ctrl and the wheel; its areas drawn dashed as the Diagonal cover view draws them (`rework_draw.js`), the picked one
    outlined with its name, a view gizmo that moves it and one white handle on a stem out of its top that sizes its
    reach. What a thing with no place takes (a change of the level's script) is outlined in the accent colour, and what
    it removes drawn as a ghost; the level's list (each level with its tick, its parts counted, its changes) stands
    under the view's row, as the EXALT view's does. A piece of the map picked another way takes the view off.
  - Tactical Preview (Shift+V) reads a built grid. Its two modes are Inspect and Movement. Pick the nearest
    visible floor. Ctrl+wheel cycles through surfaces under the pointer. Alt+wheel over the gold target or
    teal shooter moves that marker by grid levels from its floor. Zero is grounded. These temporary grid
    queries stay outside selection, Snap, history, the document and mission pictures. Inspect shows sight and
    shot type. Movement shows reach from the start automatically, with one mobility input above the dock.
    Esc steps back through the question before returning to editing.
  - A view that applies to some projects only (the EXALT view, while the project serves a data recovery or covert
    extraction; the Patches view, while the header's mission streams a Long War patch level) has its row in the Views
    list and its key only while it applies; when it stops, the view goes back to Normal.
- A check that a new handle or marker can be seen and clicked is made with other things around it (a busy map, several
  things picked), not on an empty one.

## 2. One interface

- **One way to do a thing.** Before adding a control, look for the one that already does it, and make that one do
  more if it must. A second entry point is a shortcut to the first (the Map menu's Map grid starts the rail's tool; a
  spawn panel's button opens the Landing zones view), never a second set of controls for the same edit.
- **Each kind of control has its place:**
  - the header: the logo, the project, one button for the map or the prefab that is open (its menu holds what is
    open and Open's two buttons, a map or a prefab), Build and Play, and the menus;
  - the rail: the tools, the Views button and the modifiers (snap, pivot, axes). The Views button (since 23 November
    2026) shows the icon of the view that is on; its list has a row for each view with its key, the switches of the
    view that is on under its row, and the Map grid; it opens beside the button, as the Build menu opens beside Add. A
    new view is a row of `views.js`'s VIEWS and of that list, never a button of its own on the rail;
  - the panel on the right: what is picked, and only that;
  - the Add panel: what can be placed (its maximise button makes it large, cards with large pictures, as the look
    picker shows looks; the Open window's prefabs are the same cards, `.cards` and `.card`);
  - a dialog: work apart from the map (files, a build, the project manager, settings). Kinds of one job share a
    window with sides: the Open window's Maps and Prefabs sides, a switch in each head, each side a browser made for
    its kind. A library's files (rename, duplicate, export, delete, import) are managed in its window, not on the
    rows of the panel that places from it;
  - the hint line: what the pointer is doing now. A place mode (the next click places a piece, a spawn point, an
    EXALT part or a landing zone) shows there as a banner, larger and with its kind's icon, for as long as the mode
    lasts (hints.js); a notice meanwhile shows under it.

  A new control goes where its kind is. A new place is a larger change (section 4).

- **Project folders** use the same collapsible row in Open, Save and Manage projects. Its name folds or unfolds
  the rows under it. In the manager its tick selects the matching projects inside, even while folded, and its
  menu holds Rename and Remove. Select all shown applies to visible projects. Text search looks inside closed
  folders and leaves the folds as they were when cleared.
- **The same controls on every thing** (since 23 November 2026, Discord S18). Everything that has a place in the map
  (a piece, a light, an effect, a floor box, a landing zone, the map's Skyranger, a spawn point, a mission object, a
  diagonal cover mark)
  is picked, moved, turned, copied and deleted with one set of controls, meaning the same on each:

  | Control | What it does, everywhere |
  | --- | --- |
  | Click | Picks. Ctrl or Shift+click adds or takes out, where several can be picked. A click on nothing, or Esc, lets go. |
  | Ctrl+wheel | Steps through what is under the cursor, nearest first, each notch selecting the next. |
  | G, the rail's Move | The gizmo's arrows. |
  | R, the rail's Rotate | The gizmo's ring, where the thing turns (by quarters, where it turns by quarters only). Where it doesn't turn, a hint says so and the Rotate button is dimmed. |
  | H, the rail's Size | White handles on the faces: a face dragged sizes the thing along it, the opposite face staying (Link axes: in proportion about the pivot). Where the thing keeps a size of its own (a made piece, a light's reach, a box), its own handles do it and the Size button is dimmed with the reason. |
  | V, the rail's Select | The thing picked, no handles. |
  | `[` and `]` | A quarter turn left or right, where the thing turns. |
  | Shift+drag on an arrow | Drags off a copy: the original stays, the copy is put where the drag ends, picked, one undo step. Esc during the drag makes none. |
  | Ctrl+C, the panel's Copy | Copies what is picked. |
  | Ctrl+V | The copy on the cursor (or where the view's placing puts it); a click places it, Esc stops. |
  | Ctrl+X | Copies and deletes. |
  | Delete | Deletes; Ctrl+Z brings back. |
  | Alt+X, Alt+Y, Alt+Z, the Place fold's Mirror buttons (a building's boxes: their panel's) | Mirror: what is picked reflected across the plane through the gizmo's pivot square to that axis of the gizmo (one undo step; Shift: a mirrored copy, the original staying). A thing the game keeps per tile stays on the tiles and mirrors its facing. A building's boxes go across X or Y only, Alt+Z saying why. |
  | Snap | Governs every move and turn. A thing with a least step of its own (whole tiles and levels) moves by that step, and the Snap button shows it while the thing is picked. |

  - A new kind of thing in the view takes every control of the table it can, with the same keys, and names in a hint
    the ones it can't. It adds no key or drag of its own for something the table already has (Ctrl+D, a copy at once
    beside, is the landing zones' and spawn points' shortcut and stays theirs).
  - The map's one Skyranger (in the Landing zones view, since 6 December 2026) takes them all but the copies and
    Delete: Ctrl+C, Ctrl+X, Ctrl+D, Shift+drag and Delete say in the hint that a map has one Skyranger. Its ring turns
    it to any angle with Snap off, by the Snap setting's angle with it on (`view_gizmo.js` freeTurn).
  - A part of a Long War patch level (in the Patches view, since 11 December 2026): a hidden cover block or ladder
    takes the pieces' gizmo, Delete and Ctrl+Z, and is never copied, grouped, sized or mirrored, each refusal one
    sentence in the hint (`patch_rules.js` PATCH_HINTS); the buttons that would do it (the rail's Size, the piece
    panel's Mirror and Save as prefab) are dimmed with that sentence as their tip, still saying it when clicked
    (`.dim`), so no button that does nothing looks like one that does; a rework area takes a view gizmo that moves it,
    R and the brackets saying the game reads it unturned, and its white reach handle in place of Size.
  - A model's own collision box (the asset view's Collision view in My boxes, since 19 December 2026) takes them all
    but Ctrl+D: one picked at a time, its ring turning it about the up axis to any angle with Snap off and by the Snap
    setting's angle with it on, H its six faces' white handles, Ctrl+V a copy beside the box copied, picked (the
    view has no cursor placing); Alt+X and Alt+Y turn a turned box the other way (a box is its own mirror about its
    middle, which the hint says for Alt+Z and an unturned one).
  - A thing with no place (a change of a patch level's script, the script as a whole) is switched, never moved: a tick
    in the list and On and Off in its panel, Delete on it picked meaning Off and Ctrl+Z On; G, R and the brackets say
    in the hint that it has no place of its own, and the copy keys that it isn't copied. Nothing is drawn for it but
    the outline of what it touches.
  - A view's gizmo is made by [`view_gizmo.js`](tools/viewer/web/view_gizmo.js), so the rail's buttons, G, R and V,
    Shift+drag, Esc, the press's busy test and the Snap button's step come with it. A `TransformControls` made by
    hand in a view is a fault.
  - A control that changes for one kind changes for all of them in the same commit, or the commit says why not.
- **Use the stylesheet's parts.** [`style.css`](tools/viewer/web/style.css) has a panel (`.panel`), a folding section
  with its value shown when shut (`.fold`, `.foldval`), a row of buttons (`.row`), icon buttons (`.icon`, `.actions`),
  a chip for a state (`.chip`), a choice of a few (`.seg`), a tick box (`.check`), a framed list of ticks each with its
  count at the right (`.ticklist`, `.tickval`: Clear map's parts), a note (`.lightnote`), a dialog
  (`.modal`, `.dialoghead`) and the colours as variables on `:root`. A new part is built of these. A new colour, size
  or class is added only for something none of them is, in `style.css` with a comment saying what it is for.
- **The same thing has the same name, icon and key everywhere:** in the panel, the menu, the tooltip, the hint and the
  guide. A menu item that opens a window ends in `…`; one that acts at once does not.
- What a change replaces goes out with it: the old control, its style and its words.

## 3. Panels, messages and buttons

- **A panel holds what is needed to act on the thing, and no more:** its name, what state it is in, its controls. It
  does not repeat what the view shows or what another section says.
- **Lead with the decision.** Put the current selection, the values that matter and the primary action together.
  Keep consequences visible before committing an action. Put longer instructions behind the info button
  (`.howbutton`, with the text in `.how`). Only fold secondary material with multiple useful rows of information
  or controls. Show its value on the closed line. Put a single useful detail in the parent and remove filler.
- **Make comparisons easy.** Use a bar, diagram or chart when it makes the answer quicker to see. Give the
  units, the reference for each bar and the source or revision. Mark estimates and stale data. In Build and Play,
  show disk size, custom asset share and estimated custom asset memory up front. Pair axis letters with the
  view's colours even when unselected (X red, Y blue, Z green). Keep Turn neutral.
- **State is shown short:** a chip, a count, a mark on the control that changed. A sentence is for what the user has
  to know before acting.
- **A message says what will happen in the game, in one sentence.** A warning is for what can cause a problem in the
  game, and it does not stop the edit; the rest is left unsaid or is a note.
- **A button looks like a button.** It has a border and a fill (`.row button`, `.actions button`, `.barbutton`), and
  an icon where the editor has one for the action. The action a panel or a dialog is there for is in the accent
  colour (`.primary`, `.labelled`). Bare text that acts on a click (the `.link` style) is not used for a new control;
  the few there are get a button's look when their panel is next changed.
- Use compact icons for familiar actions. Give them accessible names and short text tips on hover and keyboard
  focus, including shortcuts. Let Escape dismiss custom tips. Leave space between targets and keep a text
  label where the icon could be ambiguous.

- A made piece offers **Material…** and its **Look…** action together, even while plain. Explain what each
  covers. Keep the named material and its swatch visible when details are folded. The direct material picker
  leaves the selected pieces in view and shows how many will change. Choosing a card previews the result.
  Apply commits the whole choice in one undo step. Cancel and Escape leave the pieces and camera as they were.

## 4. Before a larger change: mock designs

A larger change is a new window, dialog, panel or view, a window or panel laid out anew, a new place for controls, or
a new way of doing something users already do. One control added to a panel in the panel's own pattern is not one,
nor is a wording or a bug fix.

For a larger change, before any of it is built:

1. Make a few designs (two to four) that differ in something that matters: the layout, where the function lives, how
   much is shown at once. Variants that differ only in a colour or a margin are one design.
2. Show each as a picture or a static page in the editor's own style (its stylesheet and parts), with the real words
   and realistic content, and a line on what it gains and what it costs. Say which one you would choose and why.
3. The person who asked for the change chooses, or mixes. Nothing is built until then, and the choice goes into the
   change's plan.

The mock designs are working material, kept in `private/` with every other picture: they do not go into the
repository.

## 5. Review every UI change

This applies to new UI and to every change in appearance or interaction, including a label, a style, a shortcut
or a bug fix. Review the affected surfaces, including other users of a shared part. Section 4's design choice
still applies to larger changes.

1. **Capture the task.** List the affected panels, dialogs, menus and views. Save comparable before and after
   renders with realistic data in `private/shots/`. For new UI show the entry point and the new state. Include
   relevant variants such as map and prefab, empty and busy lists, errors, long names and expanded details.
2. **Get an independent pass before committing.** Give a second agent who did not make the change the task,
   existing capabilities, this guide, the renders and steps to try the interaction. Ask them to inspect and
   try each affected surface, then report a finding with its impact and a suggested fix, or a pass. Only if
   a separate reviewer is unavailable, do a distinct visual and interaction pass yourself and record why.
3. **Check the result.** Can someone tell at a glance what is selected, what matters and what to do next?
   Check the items below. Try the task with pointer and keyboard, including focus, tooltips, disabled states,
   scrolling and dismissal where relevant. For affected layouts, check widths of 1280, 1024 and 800 pixels
   and a short window. For a shortcut or wording fix, exercise the task that uses it.
   Inspect at actual size. Keep signed decimals intact and actions reachable. Check that existing capabilities
   such as selecting a whole folder or just the visible results still work and have clear scope. Check that
   resizing or opening details preserves the selection and any edits.
4. **Resolve findings.** Assess each suggestion against the task and the existing behaviour. Apply worthwhile
   fixes, repeat the interaction, capture the revised result and run the targeted checks. Summarise the scope,
   independent review or fallback, evidence, fixes and remaining gaps in the change's ledger entry. Keep images
   private and log any unresolved editor bug in [KNOWN-BUGS.md](KNOWN-BUGS.md).

Use these questions in the review.

1. Could this be edited or shown in the 3D view rather than in fields (section 1)?
2. With it on, can every handle and marker near it still be told apart and clicked?
3. Is there already a control that does this, and does the new one sit where its kind goes (section 2)?
4. Is it built of the stylesheet's parts, with the names, icons and keys used elsewhere?
5. Can anything in the panel go: a sentence, a repeated value, a section (section 3)? Do its buttons look like buttons?
6. Is it a larger change? Then were the mock designs shown and one chosen (section 4)?
7. Does the thing take the controls every other thing takes (section 2), and say why where it can't?
8. How does an agent using the installed editor discover the same task, perform the permitted steps and inspect
   the result? Check [agent support](ARCHITECTURE.md#support-for-agents-in-the-installed-editor) for new controls
   and fixes alike. Keep the rules shared and test the agent path alongside the interaction.
