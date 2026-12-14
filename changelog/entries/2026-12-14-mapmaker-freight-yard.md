### Map maker: the worked example, a freight yard at dusk

- [examples/freight-yard](../../tools/mapmaking/examples/freight-yard/README.md): a brief of three lines, the
  generator that answers it ([freight_yard.py](../../tools/mapmaking/examples/freight-yard/freight_yard.py), helpers
  in [freight_yard_kit.py](../../tools/mapmaking/examples/freight-yard/freight_yard_kit.py)) and a walk-through of
  every command from an empty workspace to a baked build and the report: a cleared train yard cut to 30 by 30 tiles,
  ground laid, a site office of another map made into the workshop as a prefab of the generator's own, a boxcar
  saved from the yard as a prefab, a loading apron, two sidings, a landing, the base's pods and Meld moved into the
  layout, dusk. A workspace gets a copy in its `examples` folder
  ([EXAMPLES.txt](../../tools/mapmaking/examples/EXAMPLES.txt)); the release ships it.
- [cover_checks.py](../../tools/mapmaking/cover_checks.py): the cover audit passes over scenery that stands wholly
  past the grid (edge fences and posts were faults, containers things to judge).
- [test_skill_texts.py](../../tools/mapmaking/tests/test_skill_texts.py): a quoted name in a shown command is one
  word.
- [ARCHITECTURE.md](../../ARCHITECTURE.md): the map maker among the parts, where its commands, a generator's
  records, the skill and the examples go, the shape tools as shipped code. [AGENTS.md](../../AGENTS.md): the skill's
  one source and the test that holds its texts to the command.

Checked: the example was made by an agent that had only the shipped workspace and skill to go by, then run again
from a fresh workspace, every command of the walk-through as written (567 seconds in all, the baked build 103): the
compile, the build, cover, play and size checks pass on the quick and the baked build; the three checks that end as
failed there are answered in the walk-through (a pasted game building's own contents read as floating, a prefab's
cover audit at its doors, the shape check on a roof only a ladder reaches). The `mapmaking`, `repo` and `release`
suites.

Known gaps: not seen in the game. What the example's making found wrong or missing in the commands and the skill is
fixed in the next entry.
