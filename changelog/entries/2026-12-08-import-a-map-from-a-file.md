### Import a map from a file: what the import reads beside it, and the copy into the library

The second stage of importing a map: the server reads a map package from anywhere on the computer and copies it into
the library of imported maps, where it is listed at once and opened like a game map. The page's Import button is the
next stage; the routes are there for it.

- The import ([map_import.py](../../tools/viewer/map_import.py)): `read(file)` says what the import step shows,
  changing nothing; `import_map(file, {name, label, missions})` makes the map's folder in a scratch folder of the
  library and moves it in whole (an import that fails leaves nothing); `remove` moves a map's folder to
  `<library>/.workshop/deleted/`, keeping it. A file that is not a map package of Enemy Within (licensee 64) or of
  Enemy Unknown's format (59), version 845, is refused with a sentence; everything else is a note.
- Records found beside the file, only the lines naming its map: a build's `manifest.json` (this editor's build folder,
  the manifest one folder above `CookedPCConsole`: its records, landing zones and MiniMods lines), a map pack's
  `XComLWRMapPacks.ini` (read as the game reads it, [pack_lines.py](../../tools/upk/pack_lines.py) `read_ini`),
  `DefaultMaps.ini` (a record switched off counts where there is no live one), `DefaultLZMutator.ini`,
  `DefaultMiniMods.ini` and any other `.ini` or `.txt` with records. A map with none gets one record per mission
  kind ticked, made from the install's own abduction record as an added kind's is, streaming the game's landing intro.
- The lines kept name the map by its library name (the record's `Name` and the head of its display name, a zone's
  `MapName`, a rule's `Map`); rotation and the rest stay as found. The map's own copies beside it (`<stream>_<map>`: a
  converted map's or a build's landing copy, a build's stream copies) are named for it too, and
  [intro_copy.py](../../tools/bake/intro_copy.py) gives their cases and level actions the new name (a landing's case,
  its own unload). A stream that neither the game nor the folder has is taken out of the records with a note.
- Texture caches: a cache the map names that the game lacks is put inside the map when it lies beside it (a build's
  `<Name>_Lighting.tfc` among them), plain textures too ([inline_lighting.py](../../tools/bake/inline_lighting.py)
  `inline(classes=)`), and the map compressed as a build's is; one not beside it is a note. A map of Enemy Unknown's
  format keeps its cache beside it, with a note.
- Notes for a map of Enemy Unknown not converted for EW: many textures under 2048 texels whose largest mip entry
  holds nothing (EU-5; EW's own maps have such entries on 2048 textures only), or buildings whose floor volumes list
  no piece (EU-6). A few such textures are named in a milder note.
- Names: a name the game has, the library holds, or a project's output or a build holds is refused, and the names of
  the map's own copies under it too; the import step suggests the first free one (a build imported from the builds
  folder takes another name, so its project can build again). The label is suggested from the package name.
- The routes ([viewer.py](../../tools/viewer/viewer.py) `handle_imports`): `POST /maps/import/browse` (a file dialog
  on this computer), `/maps/import/read`, `/maps/import`, `/maps/<id>/remove` (with the projects on the map). An
  imported map is listed in the live map list at once, in label order; a removed one leaves it. The server gives the
  library's folder whole.
- One Windows dialog runner for the game folder's Browse and the import's ([gamesetup.py](../../tools/viewer/gamesetup.py)
  `windows_dialog`).

Checked: [test_map_import.py](../../tools/viewer/tests/test_map_import.py) on a scratch install with made-up map
packages ([viewer_fixtures.py](../../tools/viewer/tests/viewer_fixtures.py) `made_up_map`: a world, a level and a
texture whose mips lie in a cache of its own): records from a pack's ini, from `DefaultMaps.ini` and Long War's files,
from a made-up build folder with a manifest of the real shape; no record and made records; taken names and the
suggestion; caches found, missing, the game's, and moved inside; Enemy Unknown's empty top mips; refusals; a build
imported under a new name with its copies renamed; a failed import leaving nothing; removal; the routes through a
server. The `viewer`, `bake` and `repo` suites. On a test server with a scratch cache and library, read only from
their folders: the four converted Enemy Unknown maps of the EU pack imported with their records, landing zones and
own landings (their cases read for their maps), listed and opened in the page (headless) with no error; a built map
from the builds folder imported under a new name (its landing copy's case renamed inside, its two stream copies
renamed, its three records, five zones and MiniMods line kept for the new name), opened, and a project on it moving
one piece built quick and baked. The baked Build relit it as it relights the game's own Fast Food with the same edit:
the same counts, piece for piece, the lightmaps already inside the imported map read and written as any (KB-67, a
piece the relight fails on in both, is not the import's).

Known gaps: the page (the Import button and its dialog, the map list's Imported filter) is the next stage. A Build or
Play in game on a library map does not yet ship the streams the install lacks (its landing copy, a build's stream
copies) nor make the variant's landing from the base's own copy; a Build on a map of Enemy Unknown's format comes
later. KB-67 and F-359 are added for the relight's failure. A converted Demolition still has one effect texture with an empty top mip (`TFB_RExpl_Explo001`, a flip book),
which the import names in a note.
