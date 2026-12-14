### `mapmaker inspect --text` finds a copied piece by the mesh it copies

A trial agent's `mapmaker inspect <key> --text fence` found neither of two chain-link fences in a user's project: the
project's copies are named after their source actors (`XComDestructibleActor_1_copy9`), and `--text` read only their
targets, names and assemblies, never their meshes (`Urb_PG_FencingD`).

- [project_view.py](../../tools/mapmaking/project_view.py): each piece has its mesh and archetype (the base map's own
  from its export; a copy's those of the piece it copies, from that map's export where it is prepared here, else the
  name the map's `sources.json` found it by), and the generator's tag where a generation of the workspace kept one
  (`tags.json` of the map's newest save; a fetched project has none). `--text` reads them all, the mesh's and
  archetype's whole names (package and group) among them, and a word may drop a plural or -e ending where four letters
  are left (`fence` and `fences` find `FencingD`, which neither holds as it is). Each row shows a copy's mesh beside the
  map and actor it copies, and a tag in brackets; `data.entries` gives `mesh`, `archetype` and `tag`.
- [project_edits.py](../../tools/mapmaking/project_edits.py): with `--text`, the copies of maps not prepared here,
  which it could match by their own names alone, are said (`donor-unprepared`, skipped: how many of each map, and the
  `mapmaker prepare <map>` that lets it match them by mesh), instead of being passed over in silence. The `--text`
  help and the command's description say what it reads.
- The skill's editing page ([editing-a-project.md](../../tools/mapmaking/skill/references/editing-a-project.md)) says
  what `--text` reads and what a copy of a map not prepared here means.

Checked: [test_project_edits.py](../../tools/mapmaking/tests/test_project_edits.py) `FindingPieces`, through
`mapmaker inspect` on the made-up depot with two copies of another map's chain-link fence: `fence`, `fences`, a piece
of the mesh's name and of the archetype's each find both copies (before the change none of them did: the copies'
words held no mesh), their rows show `Urb_PG_FencingD`, and the base map's own fence sections are found as before;
with that map's export taken away the copies are not found by `fence`, the answer names the map and its `prepare`, and
a name its `sources.json` gives finds them again; a generator's tag kept beside a run is matched and shown. The
`Inspect` tests and the depot-gate example's quoted inspect rows are unchanged.

Agent use: `mapmaker inspect --help` says what `--text` reads; the answer's `donor-unprepared` finding names the
`mapmaker prepare` to run; the skill's editing page says the same.

Known gaps: the ending rule is plain (plurals and a final e); a word for a thing the mesh's name does not hold
(`chain-link` for `FencingD`) still finds nothing, and `mapmaker scene pieces <map>` or `--kind piece` with `--tiles`
lists the candidates.
