### Change lists add and change lights, effects, made pieces and buildings, and paste prefabs

- [change_things.py](../../tools/mapmaking/change_things.py), new operations of `mapmaker patch apply`
  ([change_lists.py](../../tools/mapmaking/change_lists.py) holds their fields and help):
  - `light` adds a point or spot light from the editor's recipe, made by the generator's `d.light` (a point light) or
    in the same form (a spot, with its pitch and turn); its values are the recipe's but those given.
  - `values` sets a light's values (colour, brightness, radius, falloff, cones, on), an effect's (scale, starts on,
    parameters, follow) or a sound's (radii, volume, pitch, starts on), of the project's records or the map's own (an
    override holding only the values that differ from the map's, as the editor writes it; null takes one back). The
    compiler's own rules hold: its keys, value checks and ranges (a value out of range is refused, where the Build would
    clamp it), cones a spot's only, the inner inside the outer, and a map light it calls view only (the sun, a light
    the bake made for a glowing surface, one the map's Kismet names) refused with its reason.
  - `effect` copies one of a prepared map's effects or ambient sounds (the generator's `d.effect`).
  - `wall`, `slab`, `ground` and `shell` make pieces from numbers by the generator's own helpers (a look resolved by
    the sources, a shell checked by the shape tools' check); `made` sets a made wall's, floor's or ground's numbers and
    `opening` moves an opening of a wall along it and up (or a floor's hole) or sets its edges, the move in the list's
    snap steps. Each is held to the compiler's free form (`made_edits.free_valid`): openings inside the wall, a known
    look, some size each way. A made piece of an older form without free numbers is refused with how to bring it on.
  - `building` adds a building from its floor boxes, `floors` sets a project building's floors, both held to the
    compiler's building shape (`building_edits`); `merge-buildings` is `mapmaker patch merge-buildings`' own operation.
  - `paste` places a prefab of the workspace's library by the editor's own paste: the page pastes it into a
    disposable copy of the candidate saved on the workspace's server under an id of the operation's, a name and map
    names of its own ([project_edits.py](../../tools/mapmaking/project_edits.py) `scratch_paste`), and the copy is
    taken out of the workspace's store after, whatever happened. What it made is taken into the candidate only when
    the page placed every piece of the prefab, brought its buildings, left one group of the prefab holding all it made
    and changed nothing else; otherwise the list is refused (`paste-left-out`, `paste-buildings`, `paste-group`,
    `paste-other-pieces`) and nothing is kept.
- [the skill's page](../../tools/mapmaking/skill/references/editing-a-project.md) names the operations; `mapmaker patch
  apply --help` lists each with its fields.

Checked: [test_project_edits.py](../../tools/mapmaking/tests/test_project_edits.py) `Acceptance7b`, the plan's case
through `mapmaker.main`: two lights added, an opening of the depot's made wall moved and a saved prefab pasted in one
list (the page a stand-in that pastes as the editor's does, [edit_fixtures.py](../../tools/mapmaking/tests/edit_fixtures.py)
`PastingPage`). The copy read again holds the lights at their places with their values and the spot's turn, the
opening moved by a tile with the rest of the wall as it was, every pasted piece at the corner plus its place in the
prefab, the prefab's made wall in its own look, its building's floors moved with it, and all of it in one group of the
prefab; the rest of the copy is byte for byte as it was, `inspect --kind building` reads the building in the group,
and no file or state of the disposable copy is left. A page that leaves a piece out refuses the list with nothing
kept. `EachOperation` saves a valid change of each new operation with the unrelated parts as they were and refuses an
invalid one (a brightness of 500, a view-only light, an effect the map lacks, an opening past the wall's end, a hole
past the slab, a ground shape that does not exist, a shell of no parts, a wall's end before its start, an opening
that is not there, a building of an empty floor, a floor of no width, a building merged with a wall, a paste left
short). The `mapmaking`, `repo` and `release` suites pass.

Agent use: `mapmaker patch apply --help` lists `light`, `values`, `effect`, `wall`, `slab`, `ground`, `shell`, `made`,
`opening`, `building`, `floors`, `merge-buildings` and `paste` with their fields, from the same table the parser
reads; the skill's page says what each does; `mapmaker inspect <key>` gives the targets (lights, effects, sounds, made
pieces, buildings) and the refs a list made are in the answer's `data.refs`.

Known gaps: a light is made from the recipe, not as a copy of one of the map's own lights (the Add panel's first
choice where the map has one); `values` then sets it as wanted. A paste turned by other than whole quarter turns is
the page's to place, as in the editor. The paste here is checked against a stand-in page; the real page's is not run
by this change's tests.
