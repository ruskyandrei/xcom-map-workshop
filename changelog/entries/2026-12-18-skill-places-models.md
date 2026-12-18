### The map-making skill places models

The skill that ships with the editor says how an agent places and checks a model of the workspace's assets (the asset
library plan, 22.6).

- [SKILL.md](../../tools/mapmaking/skill/SKILL.md): `model` in the generator's list, and "Shapes no game piece gives"
  says when a made shape is the answer (it fits the game's pieces, takes its materials, breaks and is walked on) and
  when a model is (a form of its own whose file exists: drawn in its own textures, no hit points, its textures in the
  map's memory), with an `api` sample.
- [models.md](../../tools/mapmaking/skill/references/models.md): placing (`d.model`, `p.model`, the pivot, the size and
  a placement's scale, mirroring, flags, refusals, the change list's `model` and `model-set`) and what to check
  (`check project`, `compile`, `check cover`'s `cover-gap`, `asset show`'s forecast and `check size`'s "Your
  assets", the build's models and `stale-assets`, `needs`, and the refusals of `publish`, `put` and `prefab import`).
- [shapes.md](../../tools/mapmaking/skill/references/shapes.md) (a shape or a model),
  [pieces.md](../../tools/mapmaking/skill/references/pieces.md) (a model is sized by its scale, never `sizeBy`),
  [prefabs.md](../../tools/mapmaking/skill/references/prefabs.md) (a prefab's model and its import) and
  [published-projects.md](../../tools/mapmaking/skill/references/published-projects.md) (a model travels by its id;
  publish and put refuse what the user's library is not known to hold).

Checked: [test_skill_texts.py](../../tools/mapmaking/tests/test_skill_texts.py) holds every `mapmaker` line and both
new `api` samples to the real commands and the generator's interface; `run_tests.py mapmaking -k test_skill_texts`
and `run_tests.py repo`.

Known gaps: none.

Agent use: a workspace's copies of the skill take these texts at `mapmaker skill update`; `mapmaker api model` and
`references/models.md` are where an agent starts.
