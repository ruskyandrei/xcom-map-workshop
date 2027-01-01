# A project the user already has

Read this before changing a map that was published to the user's editor, a map the user made or edited, or a prefab of
their library. The rule under all of it: what the user saved is theirs, a change is a small patch on what they have,
and nothing is written to their editor without their word.

## Identifying an exported map

Run `mapmaker pack-info <path> --json` on a map pack ZIP, the folder holding
`XComLWRMapPacks.ini`, or the INI itself. This reads the INI without extracting or installing files.
For one map, use `mapmaker pack-info <path> --map <name> --json` with its file name from the mission log.
The filter ignores case and accepts the optional `.upk` extension.

Each row in `data.maps` gives the file stem (`map`), `packName`, `packVersion`, the project revision used
for the build (`mapRevision`) and the Workshop version that built it (`buildVersion`). A missing value is
`null`. Keep it unknown. An installed pack may have changed since a save was made. Compare the original
export with the installed folder when investigating a report.

## Project folders

`mapmaker projects --editor <url>` lists the real folders, including empty ones. Check each project's ID, relative
path and revision. The empty folder string means the Projects root. Use forward slashes for nested paths.
Moving a project keeps the ID that fetch and put use. The following commands preview changes to files on disk.

- `mapmaker project-folder create "City streets" --editor <url>` creates a direct child of Projects.
- `mapmaker project-folder move <id> --to "City streets" --editor <url>` moves one project. Give several IDs to
  move a set together. Use `--to .` for the root.
- `mapmaker project-folder rename "City streets" --to Downtown --editor <url>` renames the directory in place,
  including everything in it.
- `mapmaker project-folder remove Downtown --editor <url>` returns its projects to the root and removes the
  empty directory. Other files, subdirectories and name collisions stop removal.

Only with the user's permission for that change, repeat the command with `--apply`. List again and check the
paths, IDs and unchanged revisions. A move back uses the same IDs and their original destination. If a project
changed or a name is taken, inspect the list again before doing anything else. Never overwrite a conflicting file.

## Editing a published map

- **After the first publish the project is the user's too.** They edit and build it in the editor (pieces deleted,
  zones and missions added within hours is normal). Run the cover audit again on their saved state before any later
  update, and whenever asked how the cover stands: pieces moved with Snap off are where it finds most.
- **Never regenerate over a published project.** `mapmaker generate` refuses a key that was fetched, published or has
  a transfer under way, before the generator runs, and names the way on. Fetch it by its key (`mapmaker fetch
  --from-key <key> --editor <url>`) as the baseline, change a copy with a patch (`mapmaker patch ...`), compile it,
  review the whole diff (`mapmaker diff <old> <new>`), and put it back with the revision it was fetched at
  (`mapmaker put <key> --editor <url>`). Tell the user to reload the editor page: an open page holds the old revision.
- **A fetch names the project exactly.** A map of the workspace that was published or fetched before is fetched again
  by its key, never by a name: `--from-key` takes the project id and the editor the map is tied to, so a project the
  user renamed is still found, and one they deleted is said, never replaced by another of its name. A project the
  workspace does not hold yet is named by its id: `mapmaker projects --editor <url>` lists the editor's projects (id,
  exact name, base map, revision, unsaved changes, the key here), and `mapmaker fetch <id> --editor <url> --key <key>`
  takes one into the folder you name. A key is never given where a project is asked for.
- **A fetch says what the project needs** of the maps it is made of: its base map, and every map its pieces come
  from (the hashes the prefabs it pasted name, read from the user's library). Each is matched by its SHA-256 against
  this workspace: present; missing, with the step that makes it (`mapmaker prepare <map>` for a base the game has,
  `mapmaker prepare` for the piece library), which the answer's next step lists first; changed (another file: the
  game's base map or a donor changed since the project took its pieces, which no step here undoes); or unavailable
  (no one supplies it). Compile, build and the checks need the base present, and a donor not present leaves its
  pieces out of the build: report a changed or unavailable map to the user, never work round it. After making what
  is missing, `mapmaker needs <key>` asks again without fetching (`data.settled` once all of it is here);
  `mapmaker needs <key> --editor <url>` also reads the user's editor, as the fetch did, for the prefabs the project
  pasted, the maps the user imported there and the models of their asset library: a model the project places that the
  workspace lacks is copied by the step it names, `mapmaker asset fetch <id> --editor <url>`, so its checks and builds
  run here.
- **A map the user imported** into the editor (not a map of the game) is said as one (`origin` imported), with the
  files its record keeps. It is copied into this workspace's own imported maps by the step the answer names:
  `mapmaker fetch-map <map> --sha256 <digest> --editor <url>`, which reads only that map's files from the editor, each
  by its hash, and keeps its package and companion files under their own names; then `mapmaker prepare <map>`. It is
  copied whole or not at all: a companion file gone from the user's folder, another file than the hash, or a map of
  that name here already as other files stops it, and the answer says what is missing, how the user provides it and
  what can't run until then. Never take a map that can't be copied for an empty one, and never rename one.
- A prepared import must match the local package, ordered mission records, streams and companion
  texture caches. If the import changed or was prepared by an older editor without that check,
  use `mapmaker prepare <map>` before opening it. A project still needs its original package hash.
- `mapmaker prepare <map>` waits for a running piece scan and any imports queued behind it.
  Use `mapmaker prepare <map> --no-library` when you need only the map scene.
- **For an imported build**, run `mapmaker prepare <map>` after an editor update, then check
  `mapmaker scene pieces <map> --each` and `mapmaker scene buildings <map>`. Check a known removal and a
  replacement by actor name. A package can retain both, but only actors still in the level belong in the scene.
  If preparation warns that the list of active objects could not be read (`unreadable-actor-list`), the editor
  may show removed pieces. Check with the original project before relying on the imported layout.
  Import keeps the build's mission records when it finds them. To use the built layout as a fresh starting point,
  run `mapmaker new <map> "Quay revision" --key quay-copy --keep-layout` with the imported map and an unused key.
  Omitting `--keep-layout` runs Clear map. The package cannot restore the original project groups.
- **For an editable checkpoint**, fetch the saved project and use `mapmaker variant <key> <new-key>`.
  Check `mapmaker diff <new-key>@parent <new-key>`. The new workspace project keeps the saved edits and groups on
  the same base with its own ID and output names. The editor binding and project picture stay with the original.
  A project's saved changes are applied once over its base map when it opens.
- **The time of day and the background sound** of a fetched project are set as on any map
  (`mapmaker settings time <key> <hours>`, `mapmaker settings sound <key> <words>`): they change the working copy
  alone, keep the save in a run, and go back with the rest by diff and put.
- **Carrying edits into the generator** works for a handful of edits: find each by place, apply it after everything is
  made (so no random choice moves), and prove the generator's output equals the published project piece for piece
  before changing it: `mapmaker generate <key> --into <new key>` generates into a map of its own beside the published
  one, and `mapmaker diff <key> <new key>` compares the two. After many edits, retire the generator for that map and
  patch only.
- **The revision moves while the user plays and saves.** Check it again right before writing; on a conflict stop,
  fetch and diff. A different file can have the same revision. Follow the carry step even then.
  Publish and put use the exact preview reference from data.proposal with --proposal and --apply.
  A project that places a model travels by its asset's id only, so the model goes first: `publish` and `put` refuse
  a project placing a model the user's library lacks (`assets-not-in-library`) or holds at an older revision than the
  workspace's (`assets-older-in-library`), naming `mapmaker asset import <id> --editor --proposal` for each. Preview
  it, tell the user what it would write, and on their yes for that model run the line it gives
  (`mapmaker asset import <id> --editor --proposal <reference> --apply`); then preview the publish or put again
  ([models.md](models.md#giving-a-model-to-the-users-library)). A model the user's own copy places, or that their
  library holds as the workspace does, needs nothing.
  If a workspace edit or destination change invalidates it, review again before sending.
- **A publish or put cut short is recovered, never sent again whole.** A lost answer, a refused picture or an outcome
  the command calls unknown leaves the transfer under way in `maps/<key>/published` (what it was sending, and what
  the editor was read back as holding). Run `mapmaker recover <key> --editor <url>`: it reads the editor and says
  what is left. `mapmaker recover <key> --editor <url> --apply` sends only that, on the very save it was made for (a
  first save's missing picture is set on that save alone), or takes what is there as the baseline when nothing is
  left. When the user saved in between, it stops with the difference and keeps their save and the transfer's copy
  apart: fetch the project again by its key (`mapmaker fetch --from-key <key> --editor <url>`) and make the change on
  the fresh copy. Name the same editor in every step (the `--editor <url>` each answer's next step gives): another
  address is another store.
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
- **A prefab of the user's library** is read, never written, to use it here. `mapmaker prefab list --editor <url>`
  lists their library (id, exact name, revision, tiles, unsaved changes, how many share a name, what this workspace
  holds of it; a file the editor can't read is said apart). `mapmaker prefab fetch <id> --editor <url>` copies one
  into the workspace's own library exactly as the editor sends it, with its preview, and records its revision and
  hash in `.mapmaker/fetched-prefabs/<id>`; it is then pasted by its name, by a generator (`ctx.paste`) on a map made
  here or by a change list's `paste` on a fetched or published map. Its answer lists the
  maps its pieces come from, matched by hash against the workspace (present, missing with the step that makes it, or
  another file: a changed donor). It never writes over the workspace's own: a prefab of that id made here or changed
  since its fetch, another of its name (any case), or an earlier fetch the user has saved again since stops it, and
  `mapmaker prefab delete <id>` then takes the workspace's copy out before a new fetch.
- **A prefab** goes to the user's library through the editor's import, written only as it was reviewed.
  `mapmaker prefab import <prefab> --editor <url>` says what would be written and names that proposal;
  `mapmaker prefab import <prefab> --editor <url> --proposal <reference> --apply` writes it, and only while the
  library's prefab is still as reviewed (its revision, its preview, no unsaved changes, the same prefabs of its name).
  Replacing the user's prefab of that id takes `--replace` on both lines, and their word. An import cut short is
  finished by `mapmaker prefab recover <prefab> --editor <url>` (then `--apply`), which sends the preview picture
  alone, never the prefab again; when the user has saved, renamed, drafted or redrawn it since, it stops, and a new
  review is the way on.

Filter the editor list with `mapmaker projects --editor --filter yard`. Pasted pieces are already
in the map. Import their source prefabs separately only if the user wants reusable copies. For a
mission picture, use `mapmaker open <key>`, then choose Map, then Map picture, then Take from the view in the workspace
and save. Always preview again after a change.
