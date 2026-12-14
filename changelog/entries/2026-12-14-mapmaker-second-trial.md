### Map maker: a trial by a second agent, the example seen in the game

A fresh Claude session was given a workspace of the trial release and a brief of three lines (a roadside diner car
park at night in the rain, a route through the diner and a quieter one round the back). It ended with a cleared
roadhouse map, a restaurant of another map pasted as a prefab, a baked build whose build and play checks pass,
pictures of the landing and both routes, nothing published, and a list of what it had to guess. That list is fixed:

- [generator_api.py](../../tools/mapmaking/generator_api.py): `mapmaker api [words]` prints what a generator can
  call (`ctx`, `ctx.doc`, `ctx.sources`, a prefab of its own), each method's signature and what it does, read from
  the code. The skill's samples are checked against the same listing
  ([test_skill_texts.py](../../tools/mapmaking/tests/test_skill_texts.py)). The methods' own words now say what had
  to be probed: what `ctx.paste` turns a prefab about, a piece's `deg`, `at_tile`'s height.
- [map_doc.py](../../tools/mapmaking/map_doc.py): `d.delete_base(actor)`, one of the base map's own things deleted
  as the editor's Delete writes it (a car goes whole).
- [page_steps.py](../../tools/mapmaking/page_steps.py): `mapmaker new ... --replace` starts a key's base over (a
  new clear, another grid), keeping its generator, sources and runs; the old project stays in the workspace's store
  and the answer says so. `prefab from-building`: the paste height in its Next line is the ground's where the
  building will stand, `--skip` matches in any case and warns of a name that skipped nothing, and the answer names
  what a wide `--pad` took from outside the building.
- [cover_checks.py](../../tools/mapmaking/cover_checks.py): a copied assembly (a car and its parts) is audited as
  one thing; a side that reads no cover says how a piece meant to give none (a thin lamp post) is placed, with its
  cover flag off. The cover plan, the build's tile plan ([build_checks.py](../../tools/mapmaking/build_checks.py))
  and `scene plan` draw the same way up as the overhead picture, and each says so. `check build` names the map's
  buildings and the base's that are gone.
- [shape_commands.py](../../tools/mapmaking/shape_commands.py): a shape finding wholly between pieces of one
  pasted prefab (a game building's own posters against its own walls) is to judge, naming the prefab's own check.
- [game_scene.py](../../tools/mapmaking/game_scene.py), [scene_study.py](../../tools/mapmaking/scene_study.py):
  `library --kind` and `scene pieces --kind` match a kind or family in any case and answer with the kinds there
  are; `scene left` says how much of the cleared play area lies bare past a smaller grid.
  [weight_checks.py](../../tools/mapmaking/weight_checks.py): `sources lightest` says how many maps are not
  prepared, whose placings it could not weigh.
- The skill: rain (the game has no falling rain: wet dressing, drips and the hurricane's sound bed)
  ([light-weather.md](../../tools/mapmaking/skill/references/light-weather.md)); a landing zone's direction and
  what a generator does about the landing's warnings
  ([missions.md](../../tools/mapmaking/skill/references/missions.md)); the hole a clear leaves past a smaller grid
  ([base-map.md](../../tools/mapmaking/skill/references/base-map.md)); how far past the edge a fence stands to
  leave the edge's tiles open ([ground.md](../../tools/mapmaking/skill/references/ground.md)); a prefab test's
  offset in units ([prefabs.md](../../tools/mapmaking/skill/references/prefabs.md)); assemblies and pieces meant to
  give no cover ([cover-audit.md](../../tools/mapmaking/skill/references/cover-audit.md)).
- The freight yard's walk-through says what was seen of it in the game
  ([EXP-151](../../research/experiments/EXP-151-map-makers-example-in-the-game.md)): it loads on Long War
  Rebalance 3, the squad stands on its landing, the workshop's door and roof ladder are walked, and it reads as the
  editor's pictures.

Checked: the `mapmaking`, `repo` and `release` suites; on the trial's own build, the cover audit now judges its 16
cars, its shape check has 3 must-be-none findings where it had 13, and `check build` names its buildings.

Known gaps: the two trial maps were not seen in the game. With a piece's cover flag off the compile also warns of
the piece's other settings (`flags-closes-tile`), which the skill says to expect. The editor names directions three
ways (the sun's dial, the prefab builder's shift, the game's landing names); the skill gives each in the overhead
picture's axes.
