# A project the user already has

Read this before changing a map that was published to the user's editor, a map the user made or edited, or a prefab of
their library. The rule under all of it: what the user saved is theirs, a change is a small patch on what they have,
and nothing is written to their editor without their word.

- **After the first publish the project is the user's too.** They edit and build it in the editor (pieces deleted,
  zones and missions added within hours is normal). Run the cover audit again on their saved state before any later
  update, and whenever asked how the cover stands: pieces moved with Snap off are where it finds most.
- **Never regenerate over a published project.** `mapmaker generate` refuses a key that was fetched, published or has
  a transfer under way, before the generator runs, and names the way on. Fetch it (`mapmaker fetch <key>
  --editor`) as the baseline, change a copy with a patch (`mapmaker patch ...`), compile it, review the whole diff
  (`mapmaker diff <old> <new>`), and put it back with the revision it was fetched at (`mapmaker put <key> --editor`).
  Tell the user to reload the editor page: an open page holds the old revision.
- **The time of day and the background sound** of a fetched project are set as on any map
  (`mapmaker settings time <key> <hours>`, `mapmaker settings sound <key> <words>`): they change the working copy
  alone, keep the save in a run, and go back with the rest by diff and put.
- **Carrying edits into the generator** works for a handful of edits: find each by place, apply it after everything is
  made (so no random choice moves), and prove the generator's output equals the published project piece for piece
  before changing it: `mapmaker generate <key> --into <new key>` generates into a map of its own beside the published
  one, and `mapmaker diff <key> <new key>` compares the two. After many edits, retire the generator for that map and
  patch only.
- **The revision moves while the user plays and saves.** Check it again right before writing; on a conflict stop,
  fetch and diff; never force.
- **A patch is a list of steps,** each of which finds what an earlier run made and does nothing then; compile before
  saving; keep the tags of what patches make in one file that grows; a later round that takes out what an earlier patch
  laid retires that patch (say so in it). Compile what the user saved too: their own moves show as warnings and notes
  (a door off the grid, trees where the Skyranger lands): report them, don't change them.
- **An older schema can't be saved by a tool as it is** (the server refuses it): make the change on a scratch copy,
  let the page open and save it there (it migrates as it opens), compare the result with the copy (only the schema
  number, the source's exporter version and record order should differ), compile, and put it only if the published
  project is still the snapshot the change began from. Never bump a schema number by hand.
- **Where a moved piece may stand** is read off the last build's tiles, not boxes: a tile column's flags show open
  ground, a piece's own tile and the tiles under a crown; mesh boxes block far too much (a plateau piece's box covers
  its whole hollow rectangle). Keep boxes for what tiles don't show: flat pieces, effects, loose piles. Look at every
  moved piece close up afterwards.
- **No rebuild after a fix to a published map:** save the project and say it needs a Build; the user builds it. Build
  only in the workspace while a map is being made.
- **A version of a published map** (a crash site of a landed map) is a new project made from the published one as it
  stands, with a new id and name, no picture, ids counted from its own number, its changes appended, published like a
  new map. Edits the user makes to one version are carried to the other with `mapmaker patch carry-edits <key> ...`:
  it takes a changed piece over only where the other still has it as the shared base had it, renames new pieces into
  the other's serials, and lists what it leaves; restrict it to boxes or actor patterns when only some edits are
  shared; a piece one version deleted has no change to carry. Compile both versions afterwards. Once the user edits a
  second version directly, carries go both ways. A version made by a generator from the saved original carries the
  user's later edits by a rerun: diff before, read the generator's log against the previous run after, look at
  pictures of the edited places, and read the original's revision again at the end.
- **The map picture** travels by the hash the project names; the picture route rewrites an opaque RGBA PNG as RGB, so
  compare pictures by their decoded colour and keep the hash it returns.
- **A prefab** goes to the user's library through the editor's import, refusing an id or name the library has unless
  replacing that revision on the user's word.
